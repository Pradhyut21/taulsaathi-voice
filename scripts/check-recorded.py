"""Exercise actual ASR, TTS, correction and confirmation using synthetic WAVs."""
import argparse
from pathlib import Path
import time

import httpx

ROOT = Path(__file__).resolve().parents[1] / "fixtures" / "audio"
SCENARIOS = {"E": ("kn", "46000"), "F": ("hi", "42000")}


def checked(response):
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:3000")
    parser.add_argument("--scenario", choices=SCENARIOS, help="E: Kannada-English; F: Hindi-English")
    parser.add_argument("--deal", type=Path, help="Recording of the deal, up to 16 seconds")
    parser.add_argument("--confirm", type=Path, help="Separate recording of the standalone confirmation")
    args = parser.parse_args()
    if args.scenario and not (args.deal and args.confirm and args.deal.is_file() and args.confirm.is_file()):
        parser.error("A regional scenario needs existing --deal and --confirm audio files.")
    if not args.scenario and (args.deal or args.confirm):
        parser.error("Choose --scenario E or F when supplying your own recordings.")
    locale, total = SCENARIOS.get(args.scenario, ("en", "41400"))
    with httpx.Client(base_url=args.url, timeout=90, trust_env=False) as client:
        for _ in range(75):
            status = checked(client.get("/api/capabilities"))
            if status["stt"]["status"] == "ready":
                break
            if status["stt"]["status"] in {"missing", "error"}:
                raise SystemExit(f"Recognizer is {status['stt']['status']}")
            time.sleep(1)
        else:
            raise SystemExit("Local speech was still initializing after 75 seconds. Retry once Settings shows ready.")
        transaction = checked(client.post("/api/transactions", json={"mode": "recorded", "locale": locale}))
        path = "/api/transactions/" + transaction["id"]

        def send(clip, transaction):
            file = clip if isinstance(clip, Path) else ROOT / (clip + ".wav")
            turn = checked(client.post(path + "/turn", json={"revision": transaction["revision"]}))
            audio = file.read_bytes()
            payload = client.post(path + "/audio", files={"clip": (file.name, audio)},
                                  data={"revision": transaction["revision"], "turn_token": turn["turn"]})
            transaction = checked(payload)
            print(file.name, transaction["state"], transaction["transcript"], transaction["prompt"], flush=True)
            result = client.post("/api/speech/synthesize", json={"locale": locale, "text": transaction["prompt"]})
            assert result.status_code == 200 and result.content.startswith(b"RIFF")
            if transaction["state"] == "REVIEWING":
                transaction = checked(client.post(path + "/review",
                                      json={"revision": transaction["revision"], "token": transaction["review_token"]}))
            return transaction

        if args.scenario:
            transaction = send(args.deal, transaction)
            if transaction["state"] != "AWAITING_CONFIRMATION" or transaction["calculation"].get("total_paise") != total:
                raise SystemExit(f"Scenario {args.scenario} deal failed: expected {total} paise; "
                                 f"heard {transaction['transcript']!r}, state {transaction['state']}.")
            assert client.get(path + "/receipt").status_code == 409
            transaction = send(args.confirm, transaction)
            if transaction["state"] != "CONFIRMED":
                raise SystemExit(f"Scenario {args.scenario} confirmation failed: heard {transaction['transcript']!r}.")
            result = checked(client.get(path + "/receipt"))
            assert result["confirmation_source"] == "recorded"
            assert result["confirmed_revision"] == transaction["revision"]
            assert result["calculation"]["total_paise"] == total
            assert client.get(path + "/receipt?format=pdf").content.startswith(b"%PDF")
            print(f"Scenario {args.scenario} produced a confirmed receipt for {total} paise from supplied audio.")
            return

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

