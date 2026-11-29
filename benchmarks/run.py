"""Measure real local recognition on labeled synthetic or consented speech."""
import argparse
from array import array
from collections import defaultdict
import io
import json
from pathlib import Path
import platform
import random
import statistics
import sys
import time
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import Config  # noqa: E402
from backend.app.parser import parse, tokens  # noqa: E402
from backend.app.speech import AudioIssue, Speech, compare  # noqa: E402


def distance(left, right):
    previous = list(range(len(right) + 1))
    for row, a in enumerate(left, 1):
        next_row = [row]
        for col, b in enumerate(right, 1):
            next_row.append(min(previous[col] + 1, next_row[-1] + 1, previous[col - 1] + int(a != b)))
        previous = next_row
    return previous[-1]


def noise(data: bytes, seed: int):
    rng = random.Random(seed)
    with wave.open(io.BytesIO(data)) as source:
        samples = array("h", source.readframes(source.getnframes()))
        modified = array("h", (max(-32768, min(32767, n + rng.randint(-580, 580))) for n in samples))
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as target:
            target.setparams(source.getparams())
            target.writeframes(modified.tobytes())
        return buffer.getvalue()


def metrics(rows):
    latency = sorted(row["millis"] for row in rows)
    fields = sorted({field for row in rows for field in row["expected"]})
    return {
        "samples": len(rows),
        "field_exact": {
            field: [sum(row["recognized"].get(field) == row["expected"][field] for row in rows if field in row["expected"]),
                    sum(field in row["expected"] for row in rows)]
            for field in fields
        },
        "parse_from_reference_errors": sum(row["parse_reference"] != row["expected"] for row in rows),
        "clarification_candidates": sum(row["needs_clarification"] for row in rows),
        "word_error_rate": round(sum(row["word_edits"] for row in rows) / sum(row["word_count"] for row in rows), 3),
        "p50_ms": round(statistics.median(latency)),
        "p95_ms": round(latency[max(0, (len(latency) * 95 + 99) // 100 - 1)]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, default=Path(__file__).with_name("expected.jsonl"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--strict", action="store_true", help="Fail if any expected field is incorrect or missing.")
    args = parser.parse_args()
    config = Config()
    speech = Speech(config)
    speech.start()
    deadline = time.monotonic() + 100
    while (speech.status == "loading" or "loading" in speech.verifier_status.values()) and time.monotonic() < deadline:
        time.sleep(0.25)
    if speech.status != "ready":
        raise SystemExit(f"The local recognizer is {speech.status}. Install the model and FFmpeg.")
    by_locale = defaultdict(list)
    for i, line in enumerate(args.expected.read_text(encoding="utf-8").splitlines()):
        case = json.loads(line)
        source = case.get("path")
        data = (args.expected.parent / source).read_bytes() if source else speech.speak(case["reference"], case["locale"], 151)
        if case.get("noise"):
            data = noise(data, i)
        start = time.perf_counter()
        try:
            result = speech.recognize(data, case["locale"], case["active"])
            heard = result.text
            parsed = parse(heard, case["active"])
            agreement, forced = compare(result, case["active"], False, config.word_threshold)
        except AudioIssue:
            heard = ""
            parsed = parse("", case["active"])
            agreement, forced = {}, {}
        expected_words = tokens(case["reference"])
        row = {**case, "transcript": heard, "recognized": parsed.values,
               "parse_reference": parse(case["reference"], case["active"]).values,
               "millis": round((time.perf_counter() - start) * 1000),
               "word_edits": distance(expected_words, tokens(heard)), "word_count": len(expected_words),
               "needs_clarification": bool(parsed.issues or forced or set(case["expected"]) - set(parsed.values)),
               "agreement": agreement}
        by_locale[case["locale"]].append(row)
        print(f"{case['id']}: {row['millis']} ms, {heard}", flush=True)
    summary = {
        "model": config.model, "processor": platform.processor(), "platform": platform.system(),
        "compute": config.compute, "threads": config.cpu_threads, "providers": speech.capabilities(),
        "kind": "synthetic unless a case declares an audio path", "by_locale": {key: metrics(rows) for key, rows in by_locale.items()},
        "samples": [row for rows in by_locale.values() for row in rows],
    }
    args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.strict:
        failed = [row["id"] for row in summary["samples"]
                  if any(row["recognized"].get(field) != expected for field, expected in row["expected"].items())]
        if failed:
            raise SystemExit("Inexact speech cases: " + ", ".join(failed))


if __name__ == "__main__":
    main()

