from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from engine.auditor import Auditor
from models.schemas import CallTranscript


def _run_default_end_to_end() -> int:
    """No-argument mode: real tests, sample audit, then the standard benchmark."""
    test_run = subprocess.run([sys.executable, "-m", "pytest", "-v"], check=False)
    if test_run.returncode:
        return test_run.returncode
    audit_code = main(["--input", "data/sample_calls.jsonl"])
    if audit_code:
        return audit_code
    from benchmarks.run_benchmarks import run
    run()
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        return _run_default_end_to_end()

    parser = argparse.ArgumentParser(description="AI voice-agent invariant auditor")
    parser.add_argument("input_positional", nargs="?", help="legacy positional JSONL input")
    parser.add_argument("--input", dest="input_flag", help="JSONL input path")
    parser.add_argument("--output", help="write deterministic JSON reports and quarantine summary")
    parser.add_argument("--findings", default="findings.jsonl", help="legacy per-finding JSONL output")
    parser.add_argument("--summary", default="summary.json", help="legacy aggregate JSON output")
    parser.add_argument("--benchmark", action="store_true", help="run the 10,000-call benchmark after auditing")
    args = parser.parse_args(argv)
    input_path = args.input_flag or args.input_positional or "data/sample_calls.jsonl"

    auditor = Auditor()
    seen = set()
    processed = quarantined = finding_count = 0
    verdicts = {}
    reports = []
    quarantine_records = []
    findings_stream = None if args.output else open(args.findings, "w", encoding="utf-8")
    try:
        with open(input_path, encoding="utf-8") as source:
            for line_no, line in enumerate(source, 1):
                if not line.strip():
                    continue
                try:
                    raw = json.loads(line)
                    call = CallTranscript.model_validate(raw)
                    if call.call_id in seen:
                        raise ValueError(f"duplicate call_id {call.call_id}")
                    seen.add(call.call_id)
                    report = auditor.audit(call)
                    payload = {
                        "call_id": report.call_id,
                        "verdict": report.verdict,
                        "findings": [f.model_dump() if hasattr(f, "model_dump") else f.__dict__ for f in report.findings],
                        "digest": report.digest,
                    }
                    reports.append(payload)
                    if findings_stream:
                        findings_stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
                    processed += 1
                    finding_count += len(report.findings)
                    verdicts[report.verdict] = verdicts.get(report.verdict, 0) + 1
                except (json.JSONDecodeError, ValueError, TypeError) as exc:
                    quarantined += 1
                    quarantine = {"line": line_no, "error": str(exc)}
                    quarantine_records.append(quarantine)
                    print(json.dumps(quarantine, ensure_ascii=False), file=sys.stderr)
    finally:
        if findings_stream:
            findings_stream.close()

    summary = {
        "processed": processed,
        "quarantined": quarantined,
        "findings": finding_count,
        "verdict_counts": verdicts,
    }
    if args.output:
        output = {"reports": reports, "quarantine": quarantine_records, "summary": summary}
        Path(args.output).write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    else:
        Path(args.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))

    if args.benchmark:
        from benchmarks.run_benchmarks import run
        run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
