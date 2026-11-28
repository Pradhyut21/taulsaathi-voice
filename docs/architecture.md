# Transaction architecture

FastAPI serves a compiled React interface on port 3000. The handler for audio decodes each bounded clip, transcribes it with local Whisper and optionally checks usable financial candidates with Vosk. All modes send text through the same Unicode normalization, deterministic parser and integer calculator. The local TTS provider speaks backend-authored templates. A browser voice is considered only if it is installed locally.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> LISTENING
    LISTENING --> TRANSCRIBING
    TRANSCRIBING --> EXTRACTING
    EXTRACTING --> CLARIFYING
    CLARIFYING --> LISTENING
    EXTRACTING --> REVIEWING
    REVIEWING --> AWAITING_CONFIRMATION: Playback complete
    AWAITING_CONFIRMATION --> LISTENING: Spoken reply
    AWAITING_CONFIRMATION --> CONFIRMED: Confirm latest revision
    EXTRACTING --> CONFIRMED: Standalone spoken confirmation
    TRANSCRIBING --> ERROR
    ERROR --> LISTENING
    LISTENING --> CANCELLED
    CONFIRMED --> [*]
    CANCELLED --> [*]
```

The server issues an audio-turn token bound to the current transaction and an independent review token bound to a revision. The browser sends the review acknowledgment when the latest spoken readback finishes, or after explicit visual review when speech output is unavailable. An utterance recognized as a standalone confirmation finalizes only that reviewed revision. Corrections, conflicts and errors clear approval eligibility. Invalid and stale operations return a recovery message.

The calculator scales decimal inputs to integer grams and paise. It rounds the final division half-up at the paise step. SQLite WAL and `BEGIN IMMEDIATE` serialize writes. The repository stores changes with before/after values and uses SQLite triggers to protect confirmed data. A replacement creates a new receipt linked to the old one. Browser mode, input source and demo status remain visible in the API; Demo entries are excluded from production history and aggregates.
