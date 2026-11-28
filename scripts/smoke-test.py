"""Smoke test the normal same-origin browser and receipt server entry points."""
import argparse
import json
import time
from urllib.request import Request, urlopen

BASE = "http://localhost:3000"


def get(path, payload=None):
    request = Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=5) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-persistence", action="store_true")
    args = parser.parse_args()
    for attempt in range(30):
        try:
            assert json.loads(get("/api/health"))["status"] == "ok"
            break
        except OSError:
            if attempt == 29:
                raise
            time.sleep(1)
    assert b"<title>TaulSaathi Voice</title>" in get("/")
    if args.check_persistence:
        assert any(tx["calculation"]["total_paise"] == "41400"
                   for tx in json.loads(get("/api/transactions?demo=true")))
        print("Confirmed receipt survived restart.")
        return
    tx = json.loads(get("/api/transactions", {"mode": "demo", "locale": "en"}))
    path = "/api/transactions/" + tx["id"]
    tx = json.loads(get(path + "/utterance", {"revision": 0, "text": "Paper 25 kg, container 2 kg, rate 20"}))
    assert tx["calculation"]["total_paise"] == "46000"
    tx = json.loads(get(path + "/utterance", {"revision": tx["revision"], "text": "No, rate 18 not 20."}))
    assert tx["calculation"]["total_paise"] == "41400"
    review = json.loads(get(path + "/review", {"revision": tx["revision"], "token": tx["review_token"]}))
    confirmed = json.loads(get(path + "/utterance", {"revision": review["revision"], "text": "Confirm"}))
    assert confirmed["confirmed_revision"] == 2
    assert get(path + "/receipt?format=pdf").startswith(b"%PDF")
    print("Home, ₹460 → ₹414 correction, revision 2, and PDF receipt passed.")


if __name__ == "__main__":
    main()

