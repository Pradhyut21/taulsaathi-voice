"""Exercise actual ASR, TTS, correction and confirmation using synthetic WAVs."""
import argparse
from pathlib import Path
import time

import httpx

ROOT = Path(__file__).resolve().parents[1] / "fixtures" / "audio"


def checked(response):
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:3000")
    args = parser.parse_args()
    with httpx.Client(base_url=args.url, timeout=90, trust_env=False) as client:
        for _ in range(75):
            status = checked(client.get("/api/capabilities"))
            if status["stt"]["status"] == "ready":
                break
            if status["stt"]["status"] in {"missing", "error"}:
                raise SystemExit(f"Recognizer is {status['stt']['status']}")
            time.sleep(1)
        transaction = checked(client.post("/api/transactions", json={"mode": "recorded", "locale": "en"}))
        path = "/api/transactions/" + transaction["id"]
        def send(clip, transaction):
            turn = checked(client.post(path + "/turn", json={"revision": transaction["revision"]}))
            audio = (ROOT / (clip + ".wav")).read_bytes()
            payload = client.post(path + "/audio", files={"clip": (clip + ".wav", audio, "audio/wav")},
                                  data={"revision": transaction["revision"], "turn_token": turn["turn"]})
            transaction = checked(payload)
            print(clip, transaction["state"], transaction["transcript"], transaction["prompt"], flush=True)
            result = client.post("/api/speech/synthesize", json={"locale": "en", "text": transaction["prompt"]})
            assert result.status_code == 200 and result.content.startswith(b"RIFF")
            if transaction["state"] == "REVIEWING":
                transaction = checked(client.post(path + "/review",
                                      json={"revision": transaction["revision"], "token": transaction["review_token"]}))
            return transaction

        transaction = send("en-paper", transaction)
        assert transaction["calculation"].get("total_paise") == "46000", transaction
        transaction = send("en-correction", transaction)
        for clarification in ("en-rate-eighteen", "en-rate-eighteen", *(["en-rate-digits"] * 4)):
            if transaction["state"] != "CLARIFYING":
                break
            assert transaction["active_field"] == "rate", transaction
            assert client.get(path + "/receipt").status_code == 409
            transaction = send(clarification, transaction)
        assert transaction["calculation"].get("total_paise") == "41400", transaction
        transaction = send("en-confirm", transaction)
        if transaction["state"] == "AWAITING_CONFIRMATION":
            assert client.get(path + "/receipt").status_code == 409
            transaction = send("en-confirm", transaction)
        result = checked(client.get(path + "/receipt"))
        assert result["confirmed_revision"] == 2 and result["confirmation_source"] == "recorded"
        assert result["calculation"]["total_paise"] == "41400"
        assert client.get(path + "/receipt?format=pdf").content.startswith(b"%PDF")
        print("Real recorded ASR and synthesis produced revision 2 and a ₹414 receipt. Audio inputs are synthetic.", flush=True)


if __name__ == "__main__":
    main()

