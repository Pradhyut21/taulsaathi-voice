# Submission checklist

| ID | Status | Evidence or remaining check |
| --- | --- | --- |
| H1 | NOT TESTED | The full browser flow passed with both recorded synthetic audio and a simulated microphone feed. Complete the correction and confirmation with a person speaking into the physical microphone. See [speech evaluation](evaluation.md) for regional-language results. |
| H2 | PASS | [Public GitHub repository](https://github.com/Pradhyut21/taulsaathi-voice). The `main` branch was verified with unauthenticated Git access. |
| H3 | PASS ON HOSTED RUNNER | A [fresh GitHub Actions runner](https://github.com/Pradhyut21/taulsaathi-voice/actions/runs/46235429302) ran `docker compose up --build --wait` with default settings. Whisper, both Vosk models and eSpeak became ready, and the ₹460 → ₹414 receipt smoke test passed. An independent friend-clone on a separate device is pending. |
| H4 | PASS | The production React output and API served on port 3000 under the local Python process. |
| H5 | PASS | Booted without an API key, account or GPU. Downloaded public speech models anonymously and ran the app using local inference. |
| H6 | PASS | No `.env` file was present for the local startup. Compose supplies defaults and the repository includes `.env.example`. |
| H7 | PASS | The shipped providers require no API key. The missing-model state was exercised and the labeled demo still worked. |
| H8 | PASS | The local commits contain about 2,500 nonblank application lines across the Python and React source, excluding generated files, locks and tests. |
| H9 | NOT TESTED | A 2:50 narrated preview shows the running Windows app with labelled guided inputs. Use the [demo script](demo-script.md) to capture live evidence, upload the video publicly or unlisted on YouTube, and test access signed out. |
| H10 | PASS | [Seven-slide PDF](pitch-deck.pdf) rendered with selectable text. It covers the problem, workflow, prototype, architecture, running requirements and verification. The [proposed launch plan](launch-plan.md) is documented separately. |
| H11 | PASS | The local app started with cached weights and Hugging Face offline mode enabled. A live hosting link is unnecessary. The Compose deployment still needs H3 evidence. |
| H12 | PASS | [Dependency notices](../THIRD_PARTY_NOTICES.md) and [synthetic fixture license](../fixtures/audio/LICENSE.md) are included. |

## Implementation verification

- 38 Python API and engine tests passed. They cover revision binding, missing values, numeric conflicts, precision, receipt immutability, concurrent confirmation, demo isolation, persistence and text extraction from receipts.
- Three Vitest checks, the clean lockfile install, the production React build and the TypeScript check passed. Four browser checks passed for the mobile workspace, microphone denial, correction, ambiguity and receipt download.
- A separate Chromium run passed the full recorded English flow with one inference thread and external browser requests blocked. A higher-thread run on this host hit local inference errors.
- A separate Chromium run passed the full simulated microphone flow using real browser recording, local ASR, spoken readback and a voice-confirmed ₹414 receipt at revision 2. Six browser checks passed across the runs.
- Local HTTP smoke test passed with speech models missing. It loaded the production home screen, ran the explicitly simulated ₹460 → ₹414 correction, confirmed revision 2 and downloaded a PDF. The same receipt survived a server restart.
- The recorded English flow used real faster-whisper and Vosk inference on synthetic clips. Whisper heard ₹18 and Vosk heard ₹14. The app held the draft, resolved the rate after repeated digits, read back ₹414 and confirmed revision 2 from a repeated standalone spoken reply. The PDF response was verified. No human-microphone test is claimed.
- [Measured 30-clip synthetic speech benchmark](evaluation.md). A synthetic clip tests the ASR implementation while leaving field usability with Kannada and Hindi speakers for future evaluation.

## Repository layout

```text
backend/app/       Voice, parser, calculator, SQLite, API and receipts
backend/tests/     Python workflow, parser and arithmetic tests
frontend/src/      Responsive React workspace and receipt views
frontend/e2e/      Browser acceptance tests
fixtures/audio/   Synthetic speech used by real model tests
benchmarks/       Corpus manifest and evaluation runner
scripts/          Local startup, model download, smoke tests and PDF generator
docs/             Deck, screenshots, architecture, evidence and launch plan
```

Judge startup is `docker compose up --build`. Open `http://localhost:3000`.
