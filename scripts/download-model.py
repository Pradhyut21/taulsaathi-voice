"""Download public, pinned model artifacts outside the Git tree."""
import argparse
import hashlib
from http.client import HTTPException
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

from huggingface_hub import snapshot_download
from filelock import FileLock

WHISPER = {
    "small": ("Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120"),
    "base": ("Systran/faster-whisper-base", "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"),
    "kannada": ("itsskofficial/livewhisper-kn-medium", "029beb6ca293362506b491afc2c85cd860b6fed3"),
}
VOSK_ORIGIN = "https://alphacephei.com/vosk/models"
VOSK_MIRROR = "https://huggingface.co/localstack/vosk-models/resolve/a0cabdd6801bd201c783afcc096208cde59fa182"
VOSK = {
    "vosk-model-small-en-in-0.4": "20663dcac4d5cb783a579c54d98339344a688e4ec6e1b4a4b059fd1235454cc7",
    "vosk-model-small-hi-0.22": "7c50a10866889f0ac21d912c20537a055a597ed09fc1d3e5bcd798f9f0017e48",
}
FILES = ("config.json", "model.bin", "tokenizer.json")
VOSK_FILES = ("am/final.mdl", "graph/Gr.fst", "graph/HCLr.fst")


def install(source: Path, target: Path):
    # Checkpoints become visible to the app in one rename, after validation.
    if target.exists():
        target.rename(source.parent / "incomplete")
    source.rename(target)


def whisper(key: str, root: Path):
    target = root / key
    if all((target / name).is_file() for name in FILES):
        return
    repo, revision = WHISPER[key]
    with tempfile.TemporaryDirectory(dir=root) as scratch:
        source = Path(scratch) / key
        snapshot_download(repo_id=repo, revision=revision, local_dir=source, token=False,
                          allow_patterns=["*.json", "*.txt", "model.bin"], max_workers=3)
        if not all((source / name).is_file() for name in FILES):
            raise RuntimeError("Whisper snapshot is missing required artifacts.")
        install(source, target)


def fetch_vosk_archive(key: str, destination: Path):
    failures = []
    for label, base in (("official server", VOSK_ORIGIN), ("mirror", VOSK_MIRROR)):
        try:
            with urllib.request.urlopen(f"{base}/{key}.zip", timeout=25) as response, destination.open("wb") as archive:
                shutil.copyfileobj(response, archive)
            with destination.open("rb") as archive:
                digest = hashlib.file_digest(archive, "sha256").hexdigest()
            if digest != VOSK[key]:
                raise ValueError(f"unexpected SHA-256 {digest}")
        except (OSError, HTTPException, ValueError) as error:
            failures.append(f"{label}: {error}")
            continue
        if failures:
            print(f"Using verified mirror for {key} after {failures[0]}", flush=True)
        return
    raise RuntimeError("; ".join(failures))


def vosk(key: str, root: Path):
    if all((root / key / name).is_file() for name in VOSK_FILES):
        return
    with tempfile.TemporaryDirectory(dir=root) as scratch:
        zip_path = Path(scratch) / "vosk.zip"
        fetch_vosk_archive(key, zip_path)
        with zipfile.ZipFile(zip_path) as archive:
            for member in archive.infolist():
                local = Path(member.filename)
                if local.is_absolute() or ".." in local.parts or not local.parts or local.parts[0] != key:
                    raise RuntimeError("Invalid model archive path.")
            archive.extractall(scratch)
        source = Path(scratch) / key
        if not all((source / name).is_file() for name in VOSK_FILES):
            raise RuntimeError(f"Missing required artifacts for {key}.")
        install(source, root / key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", default=os.environ.get("MODEL_CACHE", "model-cache"), type=Path)
    parser.add_argument("--model", choices=("base", "small"), default="small")
    parser.add_argument("--kannada", action="store_true")
    parser.add_argument("--vosk", action="store_true")
    parser.add_argument("--vosk-only", action="store_true")
    parser.add_argument("--allow-missing", action="store_true")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    jobs = [] if args.vosk_only else [(whisper, "kannada" if args.kannada else args.model)]
    if args.vosk or args.vosk_only:
        jobs.extend((vosk, key) for key in VOSK)
    failures = []
    for loader, key in jobs:
        try:
            with FileLock(str(args.cache / f".{key}.lock"), timeout=1200):
                loader(key, args.cache)
            print(f"Model available: {key}", flush=True)
        except Exception as error:
            print(f"Model unavailable: {key}: {error}", flush=True)
            failures.append(key)
    if failures and not args.allow_missing:
        raise SystemExit("Could not install: " + ", ".join(failures))


if __name__ == "__main__":
    main()

