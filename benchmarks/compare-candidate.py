import json
import os
from pathlib import Path
import sys
from huggingface_hub import snapshot_download
import run
from backend.app import speech

original = Path(__file__).with_name("expected.jsonl")
rows = [(index, json.loads(line)) for index, line in enumerate(original.read_text(encoding="utf-8").splitlines())]
regional = [(index, row) for index, row in rows if row["locale"] == os.environ["CANDIDATE_LOCALE"]]
assert len(regional) == 10
path = Path(os.environ["RUNNER_TEMP"]) / "regional-expected.jsonl"
path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for _, row in regional), encoding="utf-8")
snapshot_download(os.environ["CANDIDATE_REPO"], revision=os.environ["CANDIDATE_REV"], token=False,
                  local_dir=Path(os.environ["MODEL_CACHE"]) / "candidate", max_workers=2,
                  allow_patterns=["config.json","tokenizer.json","model.bin","preprocessor_config.json","vocabulary.*"])
old_noise = run.noise
run.noise = lambda source, j: old_noise(source, regional[j][0])
speech.HOTWORDS.clear()
sys.argv[1:] = ["--expected", str(path), "--out", "regional-results.json"]
run.main()
print(json.loads(Path("regional-results.json").read_text(encoding="utf-8"))["by_locale"])
