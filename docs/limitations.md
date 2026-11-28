# Prototype limitations

- Kannada and Hindi ASR quality varies substantially by pronunciation, environment and selected model. The benchmark contains synthetic speech. A field trial and native-speaker readback review remain open.
- Kannada uses one recognition model. The Vosk grammar is smaller than the full primary vocabulary. Two recognizers can agree on the same error.
- Confirmation requires a clear response and the latest reviewed revision. Any user can speak near the microphone. The prototype does not identify speakers, verify a sale or settle payments.
- Long or noisy clips can fail heuristics or time out. Press-to-talk, targeted prompts, a clear status and recorded or manual input are available. Speak one field when asked.
- The shipped app uses eSpeak NG and optional installed browser voices. Piper and Rust were deferred to focus verification on the complete transaction workflow.
- This local single-user database has no account isolation or synchronization. Handle exported receipts with care.
