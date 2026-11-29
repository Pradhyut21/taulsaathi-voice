# Speech and transaction evaluation

## Recorded synthetic benchmark

The app evaluated 30 eSpeak NG 1.52.0 utterances on Windows using faster-whisper 1.2.1, the pinned multilingual small model, CTranslate2 4.9.1 in INT8 with two CPU threads and MKL disabled, and the pinned Vosk Indian English and Hindi models. Hardware identified itself as an Intel x64 Family 6 Model 140 system. Ten clips were synthesized per locale. The fixture set includes regional-script and mixed-language inputs, numeric confusions, corrections, omissions and randomized additive noise. Measurements are from the local recognition and verification stage, including first-clip warm-up. They exclude spoken readback.

| Locale | Samples | Material | Gross | Tare | Rate | Clarification candidates | Tokenized WER | p50 | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English, India setting | 10 | 3/3 | 5/5 | 3/3 | 7/7 | 7/10 | 40.4% | 4.14 s | 14.76 s |
| Hindi / Hindi-English | 10 | 1/3 | 0/5 | 0/3 | 0/8 | 10/10 | 89.6% | 6.21 s | 13.55 s |
| Kannada / Kannada-English | 10 | 1/3 | 0/5 | 0/3 | 0/8 | 10/10 | 108.0% | 42.07 s | 53.99 s |

Denominators count clips with the named expected field. The primary transcript is parsed before uncertainty gating in the field columns. Clarification candidates include missing fields, conflicts and confidence or grammar disagreement. Raw word-edit counts treat a digit and its spelled form as different words. Insertions can take WER above 100%. The reference text parsed to the expected fields on all 30 cases. The recognition and spoken voice fit should be tested with consenting Kannada and Hindi speakers before a regional-live accuracy claim. The optional Kannada-tuned model was not measured in this run.

This suite does not submit confirmation attempts, so a false-confirmation rate cannot be computed from it. The separate transaction tests assert that unresolved, stale, repeated and rejected revisions cannot finalize. The benchmark includes generated noise, no recorded market background or real workers. [Full results](speech-results.json) · [Expected inputs](../benchmarks/expected.jsonl)

To reproduce, install local models and eSpeak NG, then run `python benchmarks/run.py --out evaluation.json`. Cases can reference recordings with a `path` relative to the manifest. Keep consented recordings separate from the synthetic set.

## Acceptance evidence

See [submission-checklist.md](submission-checklist.md) for the build, browser, speech and submission checks. The benchmark is a development result and the pilot metrics are targets.

## Regional decoder retest

A [fresh Linux runner](https://github.com/Pradhyut21/taulsaathi-voice/actions/runs/46235879492) repeated the 30 synthetic cases using the same pinned `small` model, INT8, two CPU threads, temperature zero and vocabulary hints for Hindi and Kannada. The table reports those two locales. The baseline above used a different Windows host, so elapsed times from the two runs do not isolate the impact of decoder changes.

| Locale | Clips | Material exact | Gross exact | Tare exact | Rate exact | Clarification candidates | p50 | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hindi / Hindi-English | 10 | 2/3 | 3/5 | 0/3 | 2/8 | 9/10 | 3.16 s | 10.15 s |
| Kannada / Kannada-English | 10 | 0/3 | 0/5 | 0/3 | 0/8 | 10/10 | 10.55 s | 15.65 s |

Both guided reference cases produced their expected receipts, ₹460 for Kannada-English and ₹420 for Hindi-English. Neither mixed-language synthetic clip achieved a complete deal. Verification with human recordings remains pending. Use the two regional commands in the [README](../README.md) for separate deal and standalone confirmation clips. The CI workflow can repeat the 30-clip benchmark via **Run workflow**. The [raw retest artifact](speech-results-tuned.json) also includes the experimental English hints, which were removed from the shipped English path after the audio smoke test asked for extra clarification.

## Language-specific model comparison

The [candidate run](https://github.com/Pradhyut21/taulsaathi-voice/actions/runs/46237167555) kept the original eSpeak text and noise seeds, used CPU INT8 inference and omitted the vocabulary hints and Vosk verifier to measure each candidate on its own.

| Candidate | Gross exact | Tare exact | Rate exact |
| --- | ---: | ---: | ---: |
| [Collabora Hindi small](https://huggingface.co/collabora/faster-whisper-small-hindi) | 1/5 | 0/3 | 2/8 |
| [LiveWhisper Kannada medium](https://huggingface.co/itsskofficial/livewhisper-kn-medium) | 0/5 | 0/3 | 0/8 |

The default remains the tuned multilingual configuration. During a reviewed transaction, the recognizer omits financial vocabulary hints so they do not influence standalone confirmation. The benchmark's `--strict` mode writes the report and exits with a failure when any expected field is wrong or missing.
