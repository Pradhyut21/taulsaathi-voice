# Third-party notices

TaulSaathi application code is open-source under the repository license. The modules, models, voices, and fonts below keep their own terms. Pinned resolution details are in the lockfiles.

| Component | Purpose and terms |
| --- | --- |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [Whisper small](https://huggingface.co/Systran/faster-whisper-small), [Whisper base](https://huggingface.co/Systran/faster-whisper-base) | Local ASR. MIT. The model downloads are separate from Git source. |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Speech activity detection used by faster-whisper. MIT. |
| [Vosk API and model catalog](https://alphacephei.com/vosk/models) | Optional numeric verifier. API and the specified English (India) and Hindi models are Apache-2.0. |
| [IIT Madras SPRING Lab Kannada medium](https://huggingface.co/vasista22/whisper-kannada-medium), [CTranslate2 conversion](https://huggingface.co/itsskofficial/livewhisper-kn-medium) | Optional Kannada model, Apache-2.0 according to the model cards. |
| [eSpeak NG](https://github.com/espeak-ng/espeak-ng) | Local voice output and synthetic samples. GPL-3.0-or-later. Installed as a separate binary. Preserve upstream license and source obligations if redistributing the binary or a prebuilt image. |
| [FFmpeg](https://ffmpeg.org/legal.html) | Audio decoding. The binary's terms depend on its build configuration. The Dockerfile uses the operating system's package. Retain applicable package copyright notices if redistributing. |
| [FastAPI](https://github.com/fastapi/fastapi), [Pydantic](https://github.com/pydantic/pydantic), [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy) | API, schemas and database adapter. MIT. |
| [SQLite](https://www.sqlite.org/copyright.html), [Uvicorn](https://github.com/encode/uvicorn), [ReportLab](https://www.reportlab.com/opensource/) | Local persistence (public domain), HTTP and PDF handling (BSD). |
| [React](https://github.com/facebook/react), [Vite](https://github.com/vitejs/vite), [Vitest](https://github.com/vitest-dev/vitest), [TypeScript](https://github.com/microsoft/TypeScript), [Playwright](https://github.com/microsoft/playwright) | React, Vite and Vitest are MIT. TypeScript and Playwright are Apache-2.0. |
| [Lucide](https://lucide.dev/license), [Inter](https://rsms.me/inter/), [Noto](https://notofonts.github.io/), [DejaVu](https://dejavu-fonts.github.io/License.html) | Icons (ISC, with upstream Feather MIT notices); self-hosted type (SIL OFL 1.1 for Inter and Noto); Linux PDF font (DejaVu upstream terms). |
| [Piper](https://github.com/OHF-Voice/piper1-gpl), [Pratham voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/pratham/medium/MODEL_CARD) | Evaluated as a possible future dependency. Uses a GPL engine. The card describes the dataset terms, and voice weight redistribution terms need verification. These files are outside the shipped app. |

The original synthetic clip text and samples are attributed in [fixtures/audio/LICENSE.md](fixtures/audio/LICENSE.md). Repository authoring included AI assistance. Check the event’s disclosure wording when submitting.
