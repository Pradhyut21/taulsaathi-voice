# TaulSaathi Voice

**Every Kilo Heard. Every Rupee Confirmed.**

TaulSaathi helps kabadiwalas and small scrap shops capture weights and prices by voice, hear the amounts back, and keep a receipt only after confirming the latest revision.

![TaulSaathi Voice running locally](docs/screenshots/workspace.png)

## Run for judging

1. Clone or unpack the source and open its root.
2. Run `docker compose up --build`.
3. Open [http://localhost:3000](http://localhost:3000).

No API keys, login, GPU or `.env` are required. The first image build needs the internet for dependencies and public speech models. After the model is present, the default speech path runs locally. Wait for **Local voice ready** if the model is loading. For good CPU performance, allow several GB of RAM to the container. On a phone, browser microphone access requires HTTPS, except on localhost.

## Try it

1. Open **Guided demo → Correct the rate**. Send the sample turns and review each readback. The total changes from ₹460 to ₹414 before the latest revision can be confirmed. Open the receipt to see both revisions.
2. Try **Resolve ₹15 or ₹50**. Confirm stays disabled while the rate is unclear. Both scenarios are labelled as sample transcript input. Demo receipts appear in History when **Demo receipts** is enabled.

- **Live voice rehearsal.** Select English and say “Paper, twenty five kilos, container two kilos, rate twenty rupees.” Check for 23 kg net and ₹460. Say “No, rate eighteen, not twenty.” Check ₹414 before saying “Confirm.” Real local recognition and a complete voice-confirmed receipt passed with synthetic English audio in the browser. Rehearse with the physical microphone before presenting.
- **Kannada-English test phrase.** “Paper ಇಪ್ಪತ್ತೈದು kilo, ಡಬ್ಬಾ ಎರಡು kilo, rate ಇಪ್ಪತ್ತು ರೂಪಾಯಿ.” The reference transcript produces ₹460. End-to-end live Kannada recognition still needs verification.
- **Hindi-English test phrase.** “Plastic पंद्रह किलो, डब्बा एक किलो, rate तीस रुपये.” The reference transcript produces ₹420. End-to-end live Hindi recognition still needs verification.
- **Recorded audio.** Choose a sample or upload a short clip, play it, and select **Transcribe clip**. Samples are labeled synthetic and go through real ASR.

Missing fields and conflicts prompt a specific question. Specify zero for a transaction without a container. If a live utterance fails, try a field at a time. Open **Settings** for the active speech provider and model.

The human walkthrough has a [2:45 script and shot list](docs/demo-script.md). The eight-slide pitch is available as a [selectable-text PDF](docs/pitch-deck.pdf) and an [editable PowerPoint](docs/pitch-deck.pptx).

## How the app verifies a transaction

```mermaid
flowchart LR
    A[Microphone or audio file] --> B[Local ASR]
    B --> C[Normalize and extract]
    C --> D{Numbers valid and clear?}
    D -->|Clarify| B
    D -->|Review| E[Integer grams and paise]
    E --> F[Read back current revision]
    F -->|Correct| C
    F -->|Confirm| G[Immutable receipt]
```

FastAPI serves the React app and stores transactions, revisions and confirmation events in SQLite. The same engine handles voice, recorded and simulated turns. By default, audio is discarded after the turn and transcripts are shown transiently. Local faster-whisper and eSpeak NG handle speech. Vosk supplies a second numeric reading where its configured grammar returns a usable candidate. Kannada uses primary ASR, clarification and full spoken readback. See [architecture](docs/architecture.md), [voice input coverage](docs/voice-flow.md), [measured results](docs/evaluation.md) and [limitations](docs/limitations.md).

## Model recovery

Compose serves the app while missing public models download in the background. The status chip shows **Downloading voice model…**, then **Loading voice model**. Guided and manual transactions work during startup. The downloader retries once and reuses complete models from disk on subsequent startups. If the Vosk server fails, a pinned mirror provides the same archives, with SHA-256 checked before installation.

For a deliberately offline, model-free startup, set both `PRELOAD_MODELS=false` and `AUTO_DOWNLOAD_MODELS=false`. If an automatic download fails, check **Settings**, or install the public weights and restart.

```sh
docker compose exec app python scripts/download-model.py --vosk
docker compose restart app
```

Use `--model base` if you need a smaller model, then recreate the service with `WHISPER_MODEL=base`. The optional Kannada model is fetched with `--kannada` and selected with `WHISPER_MODEL=kannada`. It takes roughly 1.5 GB on disk. The standard image allows up to 20 minutes for its initial attempt to preload small and the two Vosk artifacts.

Use `docker compose down` to stop. Adding `-v` deletes the local receipts and writable model cache.

## Local development

Install Node 22, Python 3.12 or 3.13, FFmpeg and eSpeak NG. On Linux with Docker, Compose is the simplest path. Without Docker:

```sh
python -m venv .venv
# Activate .venv with the appropriate shell command.
pip install -r backend/requirements.lock
npm --prefix frontend ci
npm --prefix frontend run build
python scripts/download-model.py --vosk
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 3000
```

On Windows, [scripts/start-local.ps1](scripts/start-local.ps1) supports an external runtime directory and portable eSpeak NG. Set `CT2_USE_MKL=0` before Python if Intel MKL initialization fails. OpenAPI is available at [http://localhost:3000/api/docs](http://localhost:3000/api/docs).

```sh
python -m pytest -q
ruff check backend scripts benchmarks
npm --prefix frontend run test
npm --prefix frontend run build
python scripts/smoke-test.py
# Once the local recognizer and eSpeak NG are ready:
python scripts/check-recorded.py
# Test separately recorded regional deals and their standalone confirmations:
python scripts/check-recorded.py --scenario E --deal kannada-deal.wav --confirm kannada-confirm.wav
python scripts/check-recorded.py --scenario F --deal hindi-deal.wav --confirm hindi-confirm.wav
# With the app already running and a Playwright browser installed:
npm --prefix frontend run test:e2e
# With local models and eSpeak NG installed:
python benchmarks/run.py --out evaluation.json
# Return a failing exit status if any expected speech field is missing or wrong:
python benchmarks/run.py --out evaluation.json --strict
```

If the regional transaction asks a follow-up question, supply its recorded answer with `--reply reply.wav`. Repeat `--reply` in conversation order for further clarifications. The script checks the final amount and submits the standalone confirmation only after review.

See the [submission checklist](docs/submission-checklist.md), [privacy and deployment boundaries](SECURITY.md), [license](LICENSE) and [dependency attributions](THIRD_PARTY_NOTICES.md). The Bengaluru pilot is proposed and has no reported participants or partners. [Launch plan](docs/launch-plan.md).

## AI assistance

OpenAI Codex assisted with implementation, debugging, tests, documentation, and pitch materials, including these changes. The demo labels synthetic speech, guided inputs, and generated narration. The project reports measured test outcomes and describes the pilot as proposed. Git history preserves the original commit attribution.
