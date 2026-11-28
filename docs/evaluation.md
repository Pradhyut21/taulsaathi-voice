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
