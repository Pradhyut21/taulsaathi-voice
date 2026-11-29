# Voice flow and input coverage

Start a transaction and speak the material, gross weight, tare and rate. The assistant will request missing fields one at a time. Use “No container” for zero tare. Readback covers every ingredient and the total. “No, rate eighteen not twenty” replaces the rate and triggers a new readback. Say “Confirm,” “हाँ, पक्का” or “ಹೌದು, ಖಚಿತಪಡಿಸಿ” as a standalone reply.

A low-confidence confirmation asks for a second standalone reply against the same reviewed revision. A correction clears both the pending confirmation and the old review.

The parser recognizes Arabic, Devanagari and Kannada digits, common written number words, some Romanizations, decimals and common scrap aliases. Its pound/ounce/ton/litre rejection is tested. The number lexicon is narrower than unrestricted accent or code-switch support. Kannada and Hindi synthesized text still needs native-speaker review. At a noisy site, keep turns short and repeat a single field when asked. The two-try digit mode accepts a sequence such as “one five” with units introduced by context. Mixed speech can produce unreliable transcripts even when the deterministic reference text parses correctly.

The Vosk model is evaluated on labeled fields. It compares constrained outputs when both engines have a usable value for the same field or when the current turn asks for that field. If a verifier is available but returns no targeted candidate, the app asks again. Two alternatives are spoken only when two complete values are observed. In digit mode, a weak full sequence must be repeated consistently before readback. A genuine disagreement still blocks review. Vosk is unavailable for Kannada in the supplied model set. The guided ₹15/₹50 scenario has two explicit candidates in sample text.

The local Whisper decoder uses temperature zero and language-specific vocabulary hints for materials, units and numbers. Validation and readback still apply to every recognized value. The parser accepts adjacent compound quantities such as `3 kilo 200 grams` and `twenty rupees fifty paise`, and keeps expressions joined by `or` as alternatives.
