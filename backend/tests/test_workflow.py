from array import array
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_HALF_UP

from fastapi.testclient import TestClient
from hypothesis import given, strategies as st
from pypdf import PdfReader
from io import BytesIO
import sys
from threading import Event
from types import SimpleNamespace
import pytest

from backend.app.config import Config
from backend.app.main import create_app
from backend.app.money import calculate
from backend.app.parser import parse
from backend.app.scenarios import SCENARIOS
from backend.app.speech import PRIMARY_FILES, Recognition, Speech, compare

GOLDEN = "Paper 25 kilo, dappa 2 kilo, rate 20 rupees."


@pytest.fixture
def client(tmp_path):
    config = Config(database=tmp_path / "db.sqlite", cache=tmp_path / "models", image_models=tmp_path / "image")
    with TestClient(create_app(config)) as browser:
        yield browser


def new(client, mode="demo", locale="en", **extra):
    response = client.post("/api/transactions", json={"mode": mode, "locale": locale, **extra})
    assert response.status_code == 201, response.text
    return response.json()


def call(client, tx, method, **payload):
    return client.post("/api/transactions/" + tx["id"] + "/" + method,
                       json={"revision": tx["revision"], **payload})


def say(client, tx, text):
    result = call(client, tx, "utterance", text=text)
    assert result.status_code == 200, result.text
    return result.json()


def reviewed(client, tx):
    result = call(client, tx, "review", token=tx["review_token"])
    assert result.status_code == 200, result.text
    return result.json()


def receipt(client, tx, suffix=""):
    return client.get("/api/transactions/" + tx["id"] + "/receipt" + suffix)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[scenario["id"] for scenario in SCENARIOS])
def test_guided_a_to_h(client, scenario):
    tx = new(client, locale=scenario["locale"])
    for text in scenario["turns"]:
        if tx["state"] == "REVIEWING":
            assert call(client, tx, "confirm").status_code == 409
            tx = reviewed(client, tx)
        tx = say(client, tx, text)
        if tx["issues"] or tx["state"] == "CLARIFYING":
            assert call(client, tx, "confirm").status_code == 409
    expected = scenario["expected"]
    if expected.startswith("₹"):
        result = receipt(client, tx).json()
        assert tx["state"] == "CONFIRMED"
        assert int(result["calculation"]["total_paise"]) == int(Decimal(expected[1:]) * 100)
    else:
        assert tx["state"] == ("CANCELLED" if expected == "Cancelled" else "CLARIFYING")
        assert receipt(client, tx).status_code == 409


def test_stale_duplicate_immutable_and_pdf(client):
    before = reviewed(client, say(client, new(client, mode="manual"), GOLDEN))
    after = say(client, before, "No, rate 18 not 20.")
    assert call(client, before, "review", token=before["review_token"]).json()["error"]["code"] == "STALE_REVISION"
    assert call(client, before, "confirm").json()["error"]["code"] == "STALE_REVISION"
    assert call(client, after, "confirm").status_code == 409
    current = reviewed(client, after)
    confirmed = call(client, current, "confirm")
    assert confirmed.json()["confirmed_revision"] == 2
    assert call(client, current, "confirm").json()["error"]["code"] == "ALREADY_CONFIRMED"
    assert call(client, current, "correction", text="rate 2").status_code == 409
    data = receipt(client, current).json()
    assert [rev["calculation"]["total_paise"] for rev in data["history"]] == ["46000", "41400"]
    assert data["values"]["rate"] == "1800"
    assert data["transcript"] is None
    result = receipt(client, current, "?format=pdf")
    assert result.headers["content-type"] == "application/pdf"
    assert "INR 414.00" in PdfReader(BytesIO(result.content)).pages[0].extract_text()
    assert "414" in client.get("/api/export/csv").text


def test_digit_fallback_and_rejection(client):
    tx = say(client, new(client), "Paper 25 kilo, container 2 kilo.")
    assert tx["active_field"] == "rate"
    for _ in range(2):
        tx = say(client, tx, "Not sure")
    assert "digit separately" in tx["prompt"]
    tx = reviewed(client, say(client, tx, "one five"))
    assert tx["values"]["rate"] == "1500"
    tx = say(client, tx, "No, confirm later")
    assert tx["state"] == "CLARIFYING"
    assert receipt(client, tx).status_code == 409


def test_transcript_retention_and_demo_isolation(client):
    tx = reviewed(client, say(client, new(client), GOLDEN))
    assert client.get("/api/transactions/" + tx["id"]).json()["transcript"] is None
    assert call(client, tx, "confirm").status_code == 200
    assert client.get("/api/transactions").json() == []
    assert len(client.get("/api/transactions?demo=true").json()) == 1
    assert client.get("/api/summary").json()["count"] == 0
    assert client.put("/api/settings", json={"transcripts": True}).status_code == 200
    item = say(client, new(client), GOLDEN)
    assert client.get("/api/transactions/" + item["id"]).json()["transcript"] == GOLDEN


@pytest.mark.parametrize(("phrase", "values"), [
    ("Paper 3 kilo 200 grams, no container, twenty rupees fifty paise",
     {"material": "paper", "gross": 3200, "tare": 0, "rate": 2050}),
    ("Plastic dhai kilo, dabba nahi, tees rupaye",
     {"material": "plastic", "gross": 2500, "tare": 0, "rate": 3000}),
    ("Paper ippattaidu kilo, ಡಬ್ಬಾ ಇಲ್ಲ, chalis rupayi",
     {"material": "paper", "gross": 25000, "tare": 0, "rate": 4000}),
])
def test_regional_aliases_and_compound_units(phrase, values):
    received = parse(phrase)
    assert received.values == values
    assert received.issues == {}


def test_compound_forms_preserve_conflicts_and_standalone_confirmation(client):
    assert parse("3 kilo or 200 grams").observed["gross"] == [3000, 200]
    assert parse("twenty rupees or fifty paise").observed["rate"] == [2000, 50]
    assert parse("no container, container 2 kg").issues["tare"] == "conflict"
    assert parse("haan pakka, rate tees rupaye").intent != "confirm"
    assert parse("हा पक्का").intent == "confirm"
    assert parse("हा पक्का बाद में").intent != "confirm"
    tx = say(client, new(client, locale="hi"), "Plastic dhai kilo, dabba nahi, tees rupaye")
    assert tx["calculation"]["total_paise"] == "7500"
    assert say(client, reviewed(client, tx), "haan pakka")['state'] == "CONFIRMED"


def test_missing_model_mode_and_provenance(client):
    tx = new(client, "live")
    assert call(client, tx, "utterance", text=GOLDEN).json()["error"]["code"] == "AUDIO_REQUIRED"
    turn = call(client, tx, "turn").json()["turn"]
    response = client.post("/api/transactions/" + tx["id"] + "/audio",
                           data={"revision": "0", "turn_token": turn}, files={"clip": ("x.wav", b"audio")})
    assert response.status_code == 503
    assert client.get("/api/transactions/" + tx["id"]).json()["state"] == "ERROR"


def test_missing_model_installs_in_background_and_becomes_ready(tmp_path, monkeypatch):
    config = Config(cache=tmp_path, image_models=tmp_path / "image", ffmpeg=sys.executable,
                    model="base", auto_download_models=True, use_vosk=False)
    speech = Speech(config)
    download_started, finish_download, loaded = Event(), Event(), Event()
    calls = []

    def download(*options):
        calls.append(options)
        download_started.set()
        assert finish_download.wait(5)
        model = config.cache / config.model
        model.mkdir()
        for file in PRIMARY_FILES:
            (model / file).touch()

    def load(path):
        assert path == config.cache / "base"
        assert speech.status == "loading"
        speech.status = "ready"
        loaded.set()

    monkeypatch.setattr(speech, "_download", download)
    monkeypatch.setattr(speech, "_load", load)
    speech.start()
    try:
        assert download_started.wait(5)
        assert speech.capabilities()["stt"]["status"] == "downloading"
        speech.start()
    finally:
        finish_download.set()
    assert loaded.wait(5)
    assert speech.status == "ready"
    assert calls == [("--model", "base")]


@pytest.mark.parametrize("locale", ["hi", "kn"])
def test_regional_vocabulary_hints_are_omitted_for_the_reviewed_turn(locale, monkeypatch):
    options = []

    def transcribe(audio, **kwargs):
        options.append(kwargs)
        return [SimpleNamespace(text="sample", words=[])], None

    monkeypatch.setattr("backend.app.speech.decode", lambda *args: (b"", array("h", [0])))
    speech = Speech(Config(ffmpeg=sys.executable, use_vosk=False))
    speech.status = "ready"
    speech.primary = SimpleNamespace(transcribe=transcribe)
    speech.recognize(b"fixture", locale, "rate")
    speech.recognize(b"fixture", locale, None, awaiting_confirmation=True)
    assert options[0]["hotwords"]
    assert options[1]["hotwords"] is None
    assert all(option["temperature"] == 0.0 for option in options)


def test_late_audio_and_duplicate_turn(client):
    tx = new(client, "live")
    turn = call(client, tx, "turn").json()["turn"]
    assert call(client, tx, "turn").status_code == 409
    assert call(client, tx, "cancel").status_code == 200
    response = client.post("/api/transactions/" + tx["id"] + "/audio",
                           data={"revision": "0", "turn_token": turn}, files={"clip": ("x.wav", b"audio")})
    assert response.json()["error"]["code"] == "CANCELLED"


def test_concurrent_confirmation(client):
    tx = reviewed(client, say(client, new(client, "manual"), GOLDEN))
    with ThreadPoolExecutor(max_workers=3) as pool:
        statuses = list(pool.map(lambda _: call(client, tx, "confirm").status_code, range(3)))
    assert sorted(statuses) == [200, 409, 409]


def test_persistence_and_replacement(tmp_path):
    config = Config(database=tmp_path / "persistent.sqlite")
    with TestClient(create_app(config)) as client:
        tx = reviewed(client, say(client, new(client, "manual"), GOLDEN))
        assert call(client, tx, "confirm").status_code == 200
    with TestClient(create_app(config)) as client:
        assert len(client.get("/api/transactions").json()) == 1
        replacement = new(client, "manual", replaces_id=tx["id"])
        replacement = reviewed(client, say(client, replacement, "Paper 25 kg, container 2 kg, rate 18"))
        assert call(client, replacement, "confirm").status_code == 200
        assert receipt(client, tx).json()["replacement_id"] == replacement["id"]
        assert receipt(client, tx).json()["calculation"]["total_paise"] == "46000"
        assert client.get("/api/summary").json()["total_paise"] == "41400"
        assert client.delete("/api/history").status_code == 200
        assert client.get("/api/transactions").json() == []


@pytest.mark.parametrize("phrase,field,expected", [
    ("ಕಾಗದ ೨೫ ಕಿಲೋ", "gross", 25000),
    ("कागज़ २५ किलो", "gross", 25000),
    ("plastic, ढाई kilo", "gross", 2500),
    ("plastic, ಎರಡೂವರೆ kilo", "gross", 2500),
    ("paper 750 grams", "gross", 750),
    ("gross eight hundred twenty five grams", "gross", 825),
    ("rate twenty point five", "rate", 2050),
    ("rate ₹20.50/kg", "rate", 2050),
    ("ದರ 18 ಅಲ್ಲ 20", "rate", 2000),
])
def test_normalization(phrase, field, expected):
    assert parse(phrase).values[field] == expected


@pytest.mark.parametrize("text", ["paper -5 kg", "paper 5.0000 kg", "paper 10 pounds", "paper 10 widgets", "paper 10001 kg", "paper 5.00000000000000000000001 kg"])
def test_invalid_values(text):
    assert "gross" in parse(text).issues


def test_conflicting_rates_share_the_explicit_field():
    result = parse("Paper 25 kg, container 2 kg, rate 15 or 50.")
    assert result.observed["rate"] == [1500, 5000]
    assert result.values["gross"] == 25000


def test_actual_alternatives_must_be_observed():
    result = Recognition("Fifteen", second="Fifty", verifier="applied")
    _, forced = compare(result, "rate", False, 0.6)
    assert forced["rate"] == {"reason": "conflict", "values": [1500, 5000]}
    _, forced = compare(Recognition("Fifteen", [("fifteen", 0.1)]), "rate", False, 0.6)
    assert forced["rate"] == {"reason": "weak"}


def test_uncertain_confirmation_signal():
    outcomes, _ = compare(Recognition("Confirm", [("confirm", 0.14)]), None, False, 0.6)
    assert outcomes["verifier"] == "uncertain-confirmation"


def test_digit_mode_rejects_partial_alternative_and_retains_full_disagreement():
    _, partial = compare(Recognition("one eight", second="one", verifier="applied"), "rate", True, 0.6)
    assert not partial
    _, complete = compare(Recognition("one eight", second="one five", verifier="applied"), "rate", True, 0.6)
    assert complete["rate"] == {"reason": "conflict", "values": [1800, 1500]}


def test_two_consistent_weak_digit_turns_require_a_new_review(client):
    engine = client.app.state.engine
    tx = engine.start("en", "live")

    def audio(text, forced=None):
        token = engine.open_turn(tx["id"], tx["revision"])["turn"]
        engine.begin_decode(tx["id"], token)
        return engine.utterance(tx["id"], text, tx["revision"], turn=token, agreement={}, forced=forced)

    tx = audio("Paper 25 kg, container 2 kg")
    tx = audio("unclear")
    tx = audio("unclear")
    tx = audio("one eight", {"rate": {"reason": "weak"}})
    assert tx["state"] == "CLARIFYING" and "digits again" in tx["prompt"]
    tx = audio("one five", {"rate": {"reason": "weak"}})
    assert tx["state"] == "CLARIFYING"
    tx = audio("one eight", {"rate": {"reason": "weak"}})
    assert tx["state"] == "CLARIFYING"
    tx = audio("one eight", {"rate": {"reason": "weak"}})
    assert tx["state"] == "REVIEWING" and tx["calculation"]["total_paise"] == "41400"
    assert call(client, tx, "confirm").status_code == 409


def test_weak_spoken_confirmation_requires_repeat_on_same_revision(client):
    engine = client.app.state.engine
    tx = engine.start("en", "recorded")

    def audio(text, agreement=None):
        token = engine.open_turn(tx["id"], tx["revision"])["turn"]
        engine.begin_decode(tx["id"], token)
        return engine.utterance(tx["id"], text, tx["revision"], turn=token, agreement=agreement)

    tx = reviewed(client, audio(GOLDEN))
    tx = audio("Confirm", {"verifier": "uncertain-confirmation"})
    assert tx["state"] == "AWAITING_CONFIRMATION" and "once more" in tx["prompt"]
    assert receipt(client, tx).status_code == 409
    tx = audio("Confirm", {"verifier": "uncertain-confirmation"})
    assert tx["state"] == "CONFIRMED" and tx["confirmation_source"] == "recorded"


@given(gross=st.integers(1, 10_000_000), tare=st.integers(0, 10_000_000), rate=st.integers(1, 1_000_000))
def test_integer_calculation(gross, tare, rate):
    if tare >= gross:
        with pytest.raises(ValueError):
            calculate(gross, tare, rate)
    else:
        actual = calculate(gross, tare, rate)
        expected = (Decimal((gross-tare) * rate) / 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        assert actual == {"net_g": gross - tare, "total_paise": int(expected)}


def test_half_paise_tie():
    assert calculate(1, 0, 500)["total_paise"] == 1
    assert calculate(1, 0, 499)["total_paise"] == 0

