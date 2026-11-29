import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
import json
import logging
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .config import ROOT, Config
from .engine import Engine, public_view
from .money import calculate
from .receipts import IST, csv_text, pdf
from .scenarios import SCENARIOS
from .speech import AudioIssue, Speech, compare
from .store import Problem, Store, json_text

Locale = Literal["en", "kn", "hi"]
Mode = Literal["live", "recorded", "demo", "manual"]
LOGGER = logging.getLogger(__name__)


class NewTransaction(BaseModel):
    locale: Locale = "en"
    mode: Mode = "live"
    replaces_id: str | None = None


class Version(BaseModel):
    revision: int = Field(ge=0)


class Review(Version):
    token: str = Field(min_length=32, max_length=32)


class Utterance(Version):
    text: str = Field(min_length=1, max_length=600)


class Synthesis(BaseModel):
    text: str = Field(min_length=1, max_length=650)
    locale: Locale
    speed: int = Field(default=155, ge=95, le=220)


class Settings(BaseModel):
    transcripts: bool


SAMPLES = {
    "en-paper": ("en", "Paper · 25 kg, 2 kg container, ₹20/kg"),
    "en-correction": ("en", "Correction · ₹18/kg"),
    "en-rate-eighteen": ("en", "Clarify rate · Eighteen rupees"),
    "en-rate-digits": ("en", "Clarify rate · One, eight"),
    "en-confirm": ("en", "Spoken confirmation"),
    "hi-plastic": ("hi", "Hindi · Plastic, 15 kg, ₹30/kg"),
    "kn-paper": ("kn", "Kannada · Paper, 25 kg, ₹20/kg"),
}


def wire_history(history: list[dict]) -> list[dict]:
    return [
        {**rev, "values": {key: str(value) for key, value in rev["values"].items()},
         "calculation": {key: str(value) for key, value in rev["calculation"].items()},
         "changes": {key: {**change, "old": None if change["old"] is None else str(change["old"]),
                           "new": str(change["new"])} for key, change in rev["changes"].items()}}
        for rev in history
    ]


def create_app(config: Config | None = None, speech: Speech | None = None) -> FastAPI:
    config = config or Config()
    speech = speech or Speech(config)

    @asynccontextmanager
    async def lifespan(application):
        store = Store(config.database)
        application.state.store = store
        application.state.engine = Engine(store)
        speech.start()
        yield
        store.engine.dispose()

    app = FastAPI(title="TaulSaathi Voice API", version="1.0.0", lifespan=lifespan,
                  docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")
    router = app.router

    @app.middleware("http")
    async def local_requests(request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method not in {"GET", "HEAD", "OPTIONS"} and origin and origin != str(request.base_url).rstrip("/"):
            return JSONResponse({"error": {"code": "ORIGIN", "message": "Open the app directly.", "recovery": ""}}, 403)
        if request.url.path.endswith("/audio") and request.method == "POST":
            length = request.headers.get("content-length")
            if length is None or not length.isdecimal():
                return JSONResponse({"error": {"code": "LENGTH_REQUIRED", "message": "Send audio with a known size.", "recovery": ""}}, 411)
            if int(length) > config.audio_limit + 32768:
                return JSONResponse({"error": {"code": "AUDIO_TOO_LARGE", "message": "Audio exceeds the upload limit.", "recovery": "Try a shorter clip."}}, 413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Problem)
    async def problem_handler(_request, error):
        return JSONResponse({"error": error.body}, status_code=error.status)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request, _error):
        return JSONResponse({"error": {"code": "INVALID_INPUT", "message": "Some details are missing or invalid.",
                                       "recovery": "Check the input and try again."}}, status_code=422)

    def engine() -> Engine:
        return app.state.engine

    def store() -> Store:
        return app.state.store

    @router.get("/api/health")
    def health():
        return {"status": "ok"}

    @router.get("/api/capabilities")
    def capabilities():
        return speech.capabilities()

    @router.post("/api/transactions", status_code=201)
    def start(body: NewTransaction):
        return engine().start(body.locale, body.mode, body.replaces_id)

    def history_rows(connection, demo: bool = False, *, active_only: bool = False):
        condition = "mode = 'demo'" if demo else "mode != 'demo'"
        rows = connection.execute(
            "SELECT t.payload, (SELECT r.id FROM transactions r WHERE r.replaces_id=t.id AND r.state='CONFIRMED')"
            " FROM transactions t WHERE t.state='CONFIRMED' AND " + condition + " ORDER BY t.confirmed_at DESC"
        )
        return [{**json.loads(payload), "replacement_id": replacement}
                for payload, replacement in rows if not (active_only and replacement)]

    @router.get("/api/transactions")
    def list_transactions(demo: bool = False, query: str = "", material: str = "", day: str = ""):
        with store().transaction(write=False) as connection:
            rows = history_rows(connection, demo)
            return [public_view(tx) for tx in rows
                    if (not query or query.casefold() in tx["id"])
                    and (not material or material == tx["values"]["material"])
                    and (not day or datetime.fromisoformat(tx["confirmed_at"]).astimezone(IST).date().isoformat() == day)]

    @router.get("/api/transactions/{ident}")
    def transaction(ident: str):
        return engine().get(ident)

    @router.post("/api/transactions/{ident}/utterance")
    def utterance(ident: str, body: Utterance):
        return engine().utterance(ident, body.text, body.revision)

    @router.post("/api/transactions/{ident}/correction")
    def correction(ident: str, body: Utterance):
        return engine().utterance(ident, body.text, body.revision, correction=True)

    @router.post("/api/transactions/{ident}/turn")
    def turn(ident: str, body: Version):
        return engine().open_turn(ident, body.revision)

    @router.post("/api/transactions/{ident}/turn/abort")
    def abort_turn(ident: str, body: Review):
        return engine().fail_turn(ident, body.token, "audio")

    @router.post("/api/transactions/{ident}/audio")
    async def audio(ident: str, clip: Annotated[UploadFile, File()], revision: Annotated[int, Form()],
                    turn_token: Annotated[str, Form()]):
        try:
            current = engine().begin_decode(ident, turn_token)
            if current["revision"] != revision:
                raise Problem(409, "STALE_REVISION", "This audio belongs to an earlier review.")
            data = await clip.read(config.audio_limit + 1)
            if len(data) > config.audio_limit:
                raise Problem(413, "AUDIO_TOO_LARGE", "Audio exceeds the upload limit.", "Try a shorter clip.")
            result = await asyncio.wait_for(
                run_in_threadpool(speech.recognize, data, current["locale"], current["active_field"],
                                  awaiting_confirmation=current["reviewed_revision"] == revision),
                timeout=config.asr_timeout,
            )
            outcomes, forced = compare(result, current["active_field"],
                                       current["attempts"].get(current["active_field"], 0) >= 2, config.word_threshold)
            return engine().utterance(ident, result.text, revision, turn=turn_token, agreement=outcomes, forced=forced)
        except AudioIssue as issue:
            return engine().fail_turn(ident, turn_token, issue.kind)
        except TimeoutError:
            engine().fail_turn(ident, turn_token, "audio")
            raise Problem(503, "SPEECH_TIMEOUT", "The model took too long.", "Try a shorter reply.") from None
        except Problem as error:
            if error.body["code"] in {"ALREADY_CONFIRMED", "CANCELLED", "INVALID_TRANSITION"}:
                raise
            try:
                engine().fail_turn(ident, turn_token, "audio")
            except Problem:
                pass
            raise
        except Exception as error:
            LOGGER.warning("Local audio pipeline failed with %s", type(error).__name__)
            engine().fail_turn(ident, turn_token, "audio")
            raise Problem(503, "SPEECH_FAILED", "The clip could not be transcribed.", "Try again or open the demo.") from None
        finally:
            await clip.close()

    @router.post("/api/transactions/{ident}/review")
    def review(ident: str, body: Review):
        return engine().acknowledge(ident, body.revision, body.token)

    @router.post("/api/transactions/{ident}/replay")
    def replay(ident: str):
        return engine().reset_review(ident)

    @router.post("/api/transactions/{ident}/confirm")
    def confirm_receipt(ident: str, body: Version):
        return engine().confirm(ident, body.revision)

    @router.post("/api/transactions/{ident}/cancel")
    def cancel(ident: str):
        return engine().cancel(ident)

    @router.get("/api/transactions/{ident}/revisions")
    def revisions(ident: str):
        with store().transaction(write=False) as connection:
            store().get(connection, ident)
            return wire_history(store().revisions(connection, ident))

    @router.get("/api/transactions/{ident}/receipt")
    def receipt(ident: str, format: Literal["json", "pdf"] = "json"):
        with store().transaction(write=False) as connection:
            tx = store().get(connection, ident)
            if tx["state"] != "CONFIRMED":
                raise Problem(409, "NO_RECEIPT", "Confirm the transaction before opening a receipt.")
            revision_history = store().revisions(connection, ident)
            confirmed = next(rev for rev in revision_history if rev["number"] == tx["confirmed_revision"])
            values = confirmed["values"]
            calculation = calculate(values["gross"], values["tare"], values["rate"])
            result = public_view({**tx, "values": values, "calculation": calculation})
            result.pop("review_token", None)
            result["history"] = wire_history(revision_history)
            result["replacement_id"] = next((row[0] for row in connection.execute(
                "SELECT id FROM transactions WHERE replaces_id=? AND state='CONFIRMED'", (ident,)
            )), None)
        if format == "pdf":
            return Response(pdf(result), media_type="application/pdf",
                            headers={"Content-Disposition": f'attachment; filename="TaulSaathi-{ident[:12]}.pdf"'})
        return result

    @router.get("/api/summary")
    def summary(day: str = Query(default="")):
        chosen = day or datetime.now(IST).date().isoformat()
        with store().transaction(write=False) as connection:
            rows = [tx for tx in history_rows(connection, active_only=True)
                    if datetime.fromisoformat(tx["confirmed_at"]).astimezone(IST).date().isoformat() == chosen]
        buckets: dict[str, dict] = {}
        for tx in rows:
            material = tx["values"]["material"]
            item = buckets.setdefault(material, {"material": material, "count": 0, "net_g": 0})
            item["count"] += 1
            item["net_g"] += tx["calculation"]["net_g"]
        return {"day": chosen, "count": len(rows), "net_g": str(sum(tx["calculation"]["net_g"] for tx in rows)),
                "total_paise": str(sum(tx["calculation"]["total_paise"] for tx in rows)),
                "corrected": sum(tx.get("corrections", 0) > 0 for tx in rows),
                "materials": [{**item, "net_g": str(item["net_g"])} for item in buckets.values()]}

    @router.get("/api/export/csv")
    def export():
        with store().transaction(write=False) as connection:
            data = csv_text(history_rows(connection, active_only=True))
        return Response(data, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="taulsaathi-history.csv"'})

    @router.post("/api/speech/synthesize")
    def synthesize(body: Synthesis):
        return Response(speech.speak(body.text, body.locale, body.speed), media_type="audio/wav")

    @router.get("/api/speech/samples")
    def samples():
        root = ROOT / "fixtures" / "audio"
        return [
            {"id": name, "locale": locale, "label": label}
            for name, (locale, label) in SAMPLES.items()
            if (root / (name + ".wav")).is_file()
        ]

    @router.get("/api/speech/samples/{name}")
    def sample(name: str):
        path = ROOT / "fixtures" / "audio" / (name + ".wav")
        if name not in SAMPLES or not path.is_file():
            raise Problem(404, "SAMPLE_UNAVAILABLE", "That sample is unavailable.")
        return FileResponse(path, media_type="audio/wav")

    @router.get("/api/demo/scenarios")
    def scenarios():
        return SCENARIOS

    @router.get("/api/settings")
    def settings():
        with store().transaction(write=False) as connection:
            return {"transcripts": store().setting(connection, "transcripts")}

    @router.put("/api/settings")
    def set_settings(body: Settings):
        with store().transaction() as connection:
            connection.execute("INSERT INTO settings VALUES ('transcripts', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                               (json_text(body.transcripts),))
        return body

    @router.delete("/api/history")
    def clear_history():
        with store().transaction() as connection:
            connection.execute("DELETE FROM transactions")
        return {"deleted": True}

    if (config.static_dir / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=config.static_dir / "assets"), name="assets")

    @router.get("/{path:path}", include_in_schema=False)
    def webpage(path: str):
        if path == "api" or path.startswith("api/"):
            raise Problem(404, "NOT_FOUND", "Unknown API endpoint.")
        root = config.static_dir.resolve()
        if path:
            target = (root / Path(path)).resolve()
            if target.is_relative_to(root) and target.is_file():
                return FileResponse(target)
        if (root / "index.html").is_file():
            return FileResponse(root / "index.html")
        return Response("The web interface has not been built. See README.md.", status_code=503, media_type="text/plain")

    return app


app = create_app()

