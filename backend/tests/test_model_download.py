"""Exercise the pinned archive fallback without depending on public hosts."""
import hashlib
from io import BytesIO
from pathlib import Path
import runpy
import sys
from urllib.error import HTTPError

import pytest


@pytest.fixture
def downloader():
    script = Path(__file__).resolve().parents[2] / "scripts" / "download-model.py"
    return runpy.run_path(str(script))["fetch_vosk_archive"].__globals__


@pytest.mark.parametrize("failure", ["http", "checksum"])
def test_archive_fallback_verifies_mirror(downloader, monkeypatch, tmp_path, failure):
    archive = b"pinned model archive"
    key = "test-model"
    expected = hashlib.sha256(archive).hexdigest()
    monkeypatch.setitem(downloader["VOSK"], key, expected)
    requested = []

    def fetch(url, **options):
        requested.append(url)
        if len(requested) == 1:
            if failure == "http":
                raise HTTPError(url, 500, "Internal Server Error", {}, None)
            return BytesIO(b"wrong archive")
        return BytesIO(archive)

    monkeypatch.setattr(downloader["urllib"].request, "urlopen", fetch)
    destination = tmp_path / "model.zip"
    downloader["fetch_vosk_archive"](key, destination)
    assert requested == [f"{downloader[base]}/{key}.zip" for base in ("VOSK_ORIGIN", "VOSK_MIRROR")]
    assert destination.read_bytes() == archive


def test_archive_rejects_invalid_mirror(downloader, monkeypatch, tmp_path):
    key = next(iter(downloader["VOSK"]))

    def fetch(url, **options):
        if url.startswith(downloader["VOSK_ORIGIN"]):
            raise HTTPError(url, 500, "Internal Server Error", {}, None)
        return BytesIO(b"wrong archive")

    monkeypatch.setattr(downloader["urllib"].request, "urlopen", fetch)
    with pytest.raises(RuntimeError, match="official server: HTTP Error 500.*; mirror: unexpected SHA-256"):
        downloader["vosk"](key, tmp_path)
    assert not (tmp_path / key).exists()


def test_verifier_download_attempts_hindi_after_english_fails(downloader, monkeypatch, tmp_path):
    tried = []

    def install(key, root):
        tried.append(key)
        if key == "vosk-model-small-en-in-0.4":
            raise OSError("network failure")

    monkeypatch.setitem(downloader, "vosk", install)
    monkeypatch.setattr(sys, "argv", ["download-model.py", "--vosk-only", "--cache", str(tmp_path)])
    with pytest.raises(SystemExit, match="Could not install: vosk-model-small-en-in-0.4$"):
        downloader["main"]()
    assert tried == ["vosk-model-small-en-in-0.4", "vosk-model-small-hi-0.22"]
