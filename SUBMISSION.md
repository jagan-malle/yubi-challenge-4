Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Jagan Malle
Institution & Roll Identifier: VIT-AP University | 23BCE7103
GitHub Repository Link: https://github.com/jagan-malle/yubi-challenge-4
Target Commit Hash: Submitted separately at freeze (final HEAD commit prior to Sunday 5:00 PM IST)

## 1. Problem Definition
Audit autonomous voice-agent transcripts at scale, detect policy breaches, preserve traceable evidence, and prevent unsafe conversations from being treated as compliant.

## 2. Solution Approach with use case
An operator supplies JSONL transcripts. Strict ingestion validates schema and duplicate call IDs, quarantines invalid lines, and emits redacted findings and a batch summary. The pipeline combines normalized utterance windows, deterministic validators, dialogue invariants, and an offline semantic risk score. Transparent rules prioritize explainability; the small seed classifier broadens risk coverage but requires policy-specific validation.

## 3. User Interface Design
The CLI accepts an input path and optional findings/summary paths. JSONL findings support downstream review queues; aggregate counts support monitoring.

## 4. System Architecture & Technical Approach
Python 3.11, strict Pydantic v2 schemas, Luhn and Verhoeff checksum algorithms, Unicode/spoken-digit normalization, and two consecutive agent-turn windows form the deterministic layers. TF-IDF plus logistic regression is trained offline from fixed templates with fixed random state. Canonical sorted JSON and SHA-256 produce replay-stable report digests. Container dependencies are pinned.

## 5. Invariants, Concurrency & Edge Conditions
INV-01 blocks financial discussion before both disclosure and identity verification. INV-02 flags agent latency above 800 ms. INV-03 ensures identical report digests under replay and concurrent scheduling. INV-04 quarantines malformed lines and duplicate IDs with counts. INV-05 returns BLOCK_AND_ESCALATE for critical findings. Tests cover checksums, spoken and split-turn PII, injection, malformed records, replay, and CLI behavior. Numeric excerpts are redacted.

## 6. Empirical Benchmarks & Performance Metrics
On this host: Python 3.14.4, Windows 11, 12 logical CPUs, four benchmark workers, `rules_only_fallback` scorer. For 10,000 synthetic calls, elapsed time was 7.751 s, throughput 1,290.2 calls/s, and scorer initialization 0.241 ms. Latency p50/p95/p99/max was 0.544/2.373/79.509/317.440 ms. Synthetic precision/recall/F1 was 0.8854/1.0000/0.9392; critical false-negative rate was 0.0000; traced memory peak was 19.56 MB. The linear 100,000-call projection is 77.5 s. This Windows fallback run is not a Linux/Python 3.11 scikit-learn result or production guarantee; Docker and real pytest were unavailable locally.

## 7. Trade-Off Analysis & Scalability Limits
Checksum rules reduce false positives on numeric references but cannot detect every semantic violation. The seed classifier is explainable and offline but small and uncalibrated. A serial JSONL reader and in-memory duplicate-ID set limit scale; partition by call ID, persist deduplication state, and measure model inference before adding workers. Benchmark metrics use synthetic labels and traced allocations, not real-world quality or total RSS.

## 8. AI Assistance Audit Log
AI assistants used: OpenAI Codex and Google Gemini. Upgrade review identified two failure modes in a naive regex-only numeric detector: flagging arbitrary 16-digit order references and missing card numbers spoken as words or split across turns. The implementation uses spoken-digit normalization, a two-turn window, and Luhn/Verhoeff checks instead. A concrete regression caught the password rule flagging "Never share your password"; a negation guard and regression test fixed it. Tests cover valid/invalid checksums and a non-card reference.
