from hashlib import sha256
import json

from .language import line, readback
from .money import calculate, show_value
from .parser import FIELDS, NUMERIC_FIELDS, Parsed, parse
from .store import Problem, Store, identifier, json_text, now

OPEN = {"IDLE", "CLARIFYING", "REVIEWING", "AWAITING_CONFIRMATION", "ERROR"}
TRANSITIONS = {
    "IDLE": {"LISTENING", "EXTRACTING", "CANCELLED"},
    "LISTENING": {"TRANSCRIBING", "CANCELLED", "ERROR"},
    "TRANSCRIBING": {"EXTRACTING", "CANCELLED", "ERROR"},
    "EXTRACTING": {"CLARIFYING", "REVIEWING", "AWAITING_CONFIRMATION", "CONFIRMED", "CANCELLED"},
    "CLARIFYING": {"LISTENING", "EXTRACTING", "CANCELLED"},
    "REVIEWING": {"LISTENING", "EXTRACTING", "AWAITING_CONFIRMATION", "CANCELLED"},
    "AWAITING_CONFIRMATION": {"LISTENING", "EXTRACTING", "CONFIRMED", "CANCELLED"},
    "ERROR": {"LISTENING", "EXTRACTING", "CANCELLED"},
    "CONFIRMED": set(),
    "CANCELLED": set(),
}


def advance(tx: dict, state: str):
    if state not in TRANSITIONS[tx["state"]]:
        raise Problem(409, "INVALID_TRANSITION", "That action is unavailable in this step.", "Refresh the transaction.")
    tx["state"] = state


def ensure_open(tx: dict):
    if tx["state"] == "CONFIRMED":
        raise Problem(409, "ALREADY_CONFIRMED", "This receipt is already confirmed.", "Open the existing receipt.")
    if tx["state"] == "CANCELLED":
        raise Problem(409, "CANCELLED", "This transaction was cancelled.", "Start a new transaction.")


def stale():
    return Problem(409, "STALE_REVISION", "This reply is for an older review.", "Listen to the latest readback.")


def final_data(tx: dict) -> dict:
    return {key: tx[key] for key in (
        "id", "locale", "mode", "created_at", "confirmed_at", "confirmed_revision", "confirmation_source",
        "values", "calculation", "replaces_id",
    )}


def public_view(tx: dict, transcript: str | None = None) -> dict:
    result = {key: value for key, value in tx.items()
              if key not in {"turn", "attempts", "return_state", "transcript", "pending_digits", "pending_confirmation"}}
    result["values"] = {k: str(v) for k, v in tx["values"].items()}
    result["calculation"] = {k: str(v) for k, v in tx["calculation"].items()}
    result["transcript"] = transcript if transcript is not None else tx.get("transcript")
    return result


class Engine:
    def __init__(self, store: Store):
        self.store = store

    def start(self, locale: str, mode: str, replaces_id: str | None = None) -> dict:
        created = now()
        tx = {"id": identifier(), "locale": locale, "mode": mode, "state": "IDLE", "created_at": created,
              "revision": 0, "reviewed_revision": None, "review_token": None, "confirmed_revision": None,
              "values": {}, "units": {}, "calculation": {}, "issues": {}, "attempts": {},
              "active_field": None, "turn": None, "prompt": line(locale, "greeting"),
              "replaces_id": replaces_id, "agreement": {}, "alternatives": [], "corrections": 0}
        with self.store.transaction() as connection:
            if replaces_id:
                prior = self.store.get(connection, replaces_id)
                if prior["state"] != "CONFIRMED" or prior["mode"] == "demo" or mode == "demo":
                    raise Problem(409, "INVALID_REPLACEMENT", "Choose a confirmed receipt to replace.")
            self.store.insert(connection, tx)
        return public_view(tx)

    def get(self, ident: str) -> dict:
        with self.store.transaction(write=False) as connection:
            return public_view(self.store.get(connection, ident))

    def acknowledge(self, ident: str, revision: int, token: str) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            ensure_open(tx)
            if tx["revision"] != revision or tx["review_token"] != token:
                raise stale()
            if tx["state"] == "AWAITING_CONFIRMATION":
                return public_view(tx)
            if tx["state"] != "REVIEWING" or tx["issues"] or not tx["calculation"]:
                raise Problem(409, "NOT_REVIEWABLE", "The values still need review.", "Resolve outstanding fields.")
            tx["reviewed_revision"] = revision
            advance(tx, "AWAITING_CONFIRMATION")
            self.store.save(connection, tx)
            return public_view(tx)

    def cancel(self, ident: str) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            if tx["state"] != "CANCELLED":
                ensure_open(tx)
                self._cancel(tx)
                self.store.save(connection, tx)
            return public_view(tx)

    def _cancel(self, tx: dict):
        advance(tx, "CANCELLED")
        tx.update(turn=None, review_token=None, reviewed_revision=None, prompt=line(tx["locale"], "cancelled"))

    def _confirm(self, connection, tx: dict, revision: int, source: str):
        ensure_open(tx)
        if tx["revision"] != revision:
            raise stale()
        if tx["state"] not in {"AWAITING_CONFIRMATION", "EXTRACTING"} or tx["reviewed_revision"] != revision or tx["issues"]:
            raise Problem(409, "NOT_REVIEWED", "The latest revision still needs a complete readback.", "Listen to the current values.")
        if tx["replaces_id"] and connection.execute(
            "SELECT 1 FROM transactions WHERE replaces_id=? AND state='CONFIRMED'", (tx["replaces_id"],)
        ).fetchone():
            raise Problem(409, "REPLACEMENT_EXISTS", "This receipt already has a replacement.")
        confirmed = now()
        tx.pop("pending_confirmation", None)
        advance(tx, "CONFIRMED")
        tx.update(confirmed_at=confirmed, confirmed_revision=revision, confirmation_source=source, turn=None, review_token=None,
                  prompt=line(tx["locale"], "confirmed", total=show_value("total_paise", tx["calculation"]["total_paise"])))
        canonical = json.dumps(final_data(tx), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        tx["receipt_hash"] = sha256(canonical).hexdigest()
        connection.execute("INSERT INTO confirmation_events VALUES (?,?,?,?)", (tx["id"], revision, source, confirmed))

    def confirm(self, ident: str, revision: int) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            self._confirm(connection, tx, revision, "button")
            self.store.save(connection, tx)
            return public_view(tx)

    def open_turn(self, ident: str, revision: int) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            ensure_open(tx)
            if tx["mode"] not in {"live", "recorded"} or tx["state"] not in OPEN:
                raise Problem(409, "TURN_UNAVAILABLE", "Finish the current turn first.")
            if tx["revision"] != revision:
                raise stale()
            tx["turn"] = identifier()
            advance(tx, "LISTENING")
            self.store.save(connection, tx)
            return {"turn": tx["turn"], "locale": tx["locale"], "active_field": tx["active_field"]}

    def begin_decode(self, ident: str, turn: str) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            self._check_turn(tx, turn)
            advance(tx, "TRANSCRIBING")
            self.store.save(connection, tx)
            return tx

    @staticmethod
    def _check_turn(tx: dict, turn: str):
        ensure_open(tx)
        if tx["turn"] != turn:
            raise stale()

    def fail_turn(self, ident: str, turn: str, kind: str) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            self._check_turn(tx, turn)
            advance(tx, "ERROR")
            tx.update(turn=None, review_token=None, reviewed_revision=None, pending_digits=None, pending_confirmation=None,
                      prompt=line(tx["locale"], kind))
            self.store.save(connection, tx)
            return public_view(tx)

    def reset_review(self, ident: str) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            ensure_open(tx)
            if tx["state"] not in OPEN:
                raise Problem(409, "TURN_UNAVAILABLE", "Finish the current turn first.")
            if not tx["calculation"] or tx["issues"]:
                return public_view(tx)
            advance(tx, "EXTRACTING")
            self._review(tx)
            self.store.save(connection, tx)
            return public_view(tx)

    def utterance(self, ident: str, text: str, revision: int, *, turn: str | None = None,
                  agreement: dict | None = None, forced: dict | None = None, correction: bool = False) -> dict:
        with self.store.transaction() as connection:
            tx = self.store.get(connection, ident)
            ensure_open(tx)
            if tx["revision"] != revision:
                raise stale()
            if turn is not None:
                self._check_turn(tx, turn)
            elif tx["mode"] not in {"demo", "manual"}:
                raise Problem(409, "AUDIO_REQUIRED", "This mode requires a recorded voice reply.")
            if turn is None and tx["state"] not in OPEN:
                raise Problem(409, "TURN_UNAVAILABLE", "Finish the current turn first.")
            advance(tx, "EXTRACTING")
            tx["turn"] = None
            active = tx.get("active_field")
            parsed = parse(text, active, digits_mode=tx["attempts"].get(active, 0) >= 2)
            if correction and parsed.intent in {"confirm", "cancel"}:
                raise Problem(422, "CORRECTION_REQUIRED", "Say which field and value should change.")
            if self.store.setting(connection, "transcripts"):
                tx["transcript"] = text
            previous_confirmation = tx.pop("pending_confirmation", None)
            if parsed.intent == "confirm" and not forced:
                if tx["reviewed_revision"] == revision:
                    uncertain = (agreement or {}).get("verifier") == "uncertain-confirmation"
                    if uncertain and previous_confirmation != revision:
                        advance(tx, "AWAITING_CONFIRMATION")
                        tx.update(pending_confirmation=revision, prompt=line(tx["locale"], "confirm_repeat"))
                    else:
                        source = "voice" if tx["mode"] == "live" else tx["mode"]
                        self._confirm(connection, tx, revision, source)
                elif tx["calculation"] and not tx["issues"]:
                    self._review(tx)
                else:
                    self._ask(tx, active or next(field for field in FIELDS if field not in tx["values"]))
            elif parsed.intent == "cancel":
                self._cancel(tx)
            elif parsed.intent == "repeat" and tx["calculation"] and not tx["issues"]:
                self._review(tx)
            elif parsed.intent == "reject":
                self._invalidate(tx)
                tx["active_field"] = None
                advance(tx, "CLARIFYING")
                tx["prompt"] = line(tx["locale"], "correct")
            else:
                self._apply(connection, tx, parsed, agreement or {}, forced or {})
            if turn is not None and agreement is not None:
                connection.execute("INSERT INTO speech_turns VALUES (?,?,?,?,?)",
                                   (turn, ident, tx["revision"], now(), json_text({
                                       "outcomes": agreement, "clarifications": forced or {},
                                   })))
            self.store.save(connection, tx)
            return public_view(tx, text)

    @staticmethod
    def _invalidate(tx: dict):
        tx["review_token"] = None
        tx["reviewed_revision"] = None
        tx.pop("pending_confirmation", None)

    def _review(self, tx: dict, old_rate: int | None = None):
        self._invalidate(tx)
        advance(tx, "REVIEWING")
        tx.update(review_token=identifier(), active_field=None, alternatives=[],
                  prompt=readback(tx["locale"], tx["values"], tx["calculation"], old_rate))

    def _ask(self, tx: dict, field: str, reasons: dict | None = None, alternatives: list | None = None):
        self._invalidate(tx)
        advance(tx, "CLARIFYING")
        tx["active_field"] = field
        tx["alternatives"] = alternatives or []
        locale = tx["locale"]
        question = line(locale, field)
        if field in NUMERIC_FIELDS and tx["attempts"].get(field, 0) >= 2:
            tx["prompt"] = line(locale, "digits", question=question)
        elif alternatives and len(alternatives) == 2:
            first, second = (show_value(field, value) for value in alternatives)
            tx["prompt"] = line(locale, "conflict", first=first, second=second, question=question)
        elif reasons and reasons.get(field) not in {None, "missing"}:
            key = "invalid" if reasons[field] in {"range", "units"} else "repeat"
            tx["prompt"] = line(locale, key, question=question)
        else:
            tx["prompt"] = question

    def _apply(self, connection, tx: dict, parsed: Parsed, agreement: dict, forced: dict):
        old_values = tx["values"].copy()
        old_units = tx["units"].copy()
        previous_active = tx["active_field"]
        issues = {k: v for k, v in tx["issues"].items() if v != "missing"}
        current = parsed.issues | {field: item["reason"] for field, item in forced.items()}
        alternatives = parsed.observed | {k: v.get("values", []) for k, v in forced.items()}
        pending_digits = tx.pop("pending_digits", None)
        if (previous_active in NUMERIC_FIELDS and tx["attempts"].get(previous_active, 0) >= 2
                and current.get(previous_active) == "weak" and previous_active not in parsed.issues
                and previous_active in parsed.values):
            candidate = {"field": previous_active, "value": parsed.values[previous_active]}
            if pending_digits == candidate:
                current.pop(previous_active)
                agreement[previous_active] = "repeated-digits"
            else:
                tx["pending_digits"] = candidate
        for field, value in parsed.values.items():
            if field not in current:
                tx["values"][field] = value
                if field in parsed.units:
                    tx["units"][field] = parsed.units[field]
                issues.pop(field, None)
                tx["attempts"].pop(field, None)
        if previous_active and previous_active not in parsed.values and previous_active not in current:
            current.setdefault(previous_active, "unclear")
        issues.update(current)
        for field in FIELDS:
            if field not in tx["values"]:
                issues.setdefault(field, "missing")
        wrong_weights = False
        if "gross" in tx["values"] and "tare" in tx["values"] and tx["values"]["tare"] >= tx["values"]["gross"]:
            issues.update(gross="weights", tare="weights")
            wrong_weights = True
        if tx["values"].get("rate") == 0:
            issues["rate"] = "range"
        tx["issues"] = issues
        tx["agreement"] = agreement
        tx["calculation"] = {} if issues else calculate(tx["values"]["gross"], tx["values"]["tare"], tx["values"]["rate"])
        changed = {field: {"old": old_values.get(field), "new": value, "old_unit": old_units.get(field),
                           "new_unit": tx["units"].get(field)}
                   for field, value in tx["values"].items()
                   if old_values.get(field) != value or old_units.get(field) != tx["units"].get(field)}
        if changed:
            tx["revision"] += 1
            if any(change["old"] is not None for change in changed.values()):
                tx["corrections"] = tx.get("corrections", 0) + 1
            revision = {"number": tx["revision"], "created_at": now(), "changes": changed,
                        "values": tx["values"], "calculation": tx["calculation"], "agreement": agreement, "issues": issues}
            if self.store.setting(connection, "transcripts"):
                revision["transcript"] = tx.get("transcript")
            self.store.revision(connection, tx, revision)
        if issues:
            field = next((f for f in FIELDS if f in current), next(f for f in FIELDS if f in issues))
            if previous_active == field:
                tx["attempts"][field] = tx["attempts"].get(field, 0) + 1
            self._ask(tx, field, issues, alternatives.get(field))
            if tx.get("pending_digits") and tx["pending_digits"]["field"] == field:
                tx["prompt"] = line(tx["locale"], "digits_repeat", value=show_value(field, tx["pending_digits"]["value"]))
            if wrong_weights:
                tx["prompt"] = line(tx["locale"], "weights")
        else:
            if not parsed.values and tx["calculation"]:
                advance(tx, "CLARIFYING")
                self._invalidate(tx)
                tx["prompt"] = line(tx["locale"], "correct")
            else:
                self._review(tx, old_values.get("rate"))

