# Build decisions

- Retain Python integer arithmetic as the sole production calculator. Python tests compare half-up rounding against a Decimal reference. The optional Rust port can be considered separately after a container and human voice test.
- Start with faster-whisper small. Use the configured base model on low-memory installations. Model downloads are time-bounded, pinned and separate from Git.
- Use eSpeak NG for key-free Hindi, Kannada and English output. Defer Piper pending verified voice-weights terms and a native-speech comparison.
- Keep this a Docker-first application. Real local ASR needs a persistent CPU process and artifacts, so the web UI and SQLite backend ship together.
- Use synthetic audio when the environment provides no human recording. Keep those measurements and demo data labeled, and leave human-mic acceptance open.
- The local Windows test needed `CT2_USE_MKL=0` when the standard MKL allocation failed. CTranslate2 documents this switch. [CTranslate2 environment variables](https://opennmt.net/CTranslate2/environment_variables.html)
