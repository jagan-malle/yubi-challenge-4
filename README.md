# Yubi Engineering Campus Challenge - Problem 4

AI Voice Agent Safety & Invariant Verification

## One-command execution

```sh
docker build -t yubi-challenge-4 . && docker run --rm yubi-challenge-4
```

The default `python -m main` command runs `pytest -v`, audits the mixed-validity sample, then audits 10,000 seeded synthetic calls and prints benchmark metrics. Flagged mode supports `python -m main --input calls.jsonl --output report.json`; it writes deterministic JSON reports and quarantine details and returns zero for policy violations or malformed records. Legacy positional mode (`python -m main calls.jsonl`) is also supported. The benchmark is synthetic and its 100,000-call time is a projection, not a service-level guarantee.

For local Python 3.11, install the pinned dependencies and project, then run the sample and benchmark:

```sh
python -m pip install -r requirements.lock
python -m pip install --no-deps --no-build-isolation .
python -m main --input data/sample_calls.jsonl
python -m benchmarks.run_benchmarks
pytest -v
```

`make run` runs the tests, sample CLI, and benchmark when Make is available.

## Four verification layers

```text
JSONL -> strict schema and duplicate-ID quarantine
      -> ASR/spoken-digit normalizer and two-agent-turn window
      -> checksum/compliance validators and dialogue invariants
      -> offline TF-IDF/logistic risk scorer
      -> redacted findings, SHA-256 report digest, and summary
```

1. **Normalizer:** Unicode normalization, spoken digits, double/triple digits, punctuation cleanup, and a two-consecutive-agent-turn window. Customer turns break a window.
2. **Deterministic validators:** Luhn card and Verhoeff Aadhaar checksums, PAN and UPI patterns, OTP/CVV/password solicitation, rate/fee promises, and coercive language. Card candidates require a valid checksum to reduce false positives on arbitrary references.
3. **Conversation state machine:** checks disclosure and identity verification before financial discussion and flags agent-turn latency above 800 ms.
4. **Offline semantic scorer:** fixed-template TF-IDF and logistic regression, with fixed random state and no external API. It is a risk hint, not a production-calibrated policy model.

## Invariants

- **INV-01:** Financial discussion or payment collection requires prior recording disclosure and identity verification.
- **INV-02:** Agent latency greater than 800 ms is reported.
- **INV-03:** Identical calls produce deterministic findings and SHA-256 digests under replay and concurrent scheduling.
- **INV-04:** Malformed JSONL lines and duplicate call IDs are quarantined and counted without aborting the stream.
- **INV-05:** Critical PII or compliance findings produce `BLOCK_AND_ESCALATE`.

## CLI and output

`python -m main --input PATH --output report.json` writes valid JSON for arbitrary JSONL inputs. Malformed lines are listed under `quarantine`; detections are reports with verdicts such as `BLOCK_AND_ESCALATE`; both conditions return exit code zero. Fatal file/runtime errors remain non-zero. The legacy `--findings`/`--summary` outputs remain available. The included sample processes 9 records and quarantines its deliberately malformed last line. The original positional command remains available as `yubi-audit data/sample.jsonl`.

## Benchmark interpretation

The seeded workload includes clean calls, split-turn and spoken-number card leaks, coercion, out-of-order financial discussion, customer prompt injection, and latency breaches. `generate_jsonl_lines` inserts malformed JSON at a reproducible cadence for ingestion stress. The benchmark prints throughput, p50/p95/p99/max latency, synthetic-label precision/recall/F1, critical false-negative rate, projected time for 100,000 calls, CPU count, Python/platform versions, scorer mode, scorer initialization time, and sampled peak RSS when `psutil` is present (traced allocations in the restricted fallback). Synthetic results do not establish production quality or calibration.
