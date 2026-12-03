"""Backward-compatible positional-input CLI."""
import argparse, json, sys
from pathlib import Path
from engine.auditor import Auditor
from models.schemas import CallTranscript

def main(argv=None):
    parser=argparse.ArgumentParser(description="Audit voice-agent transcript JSONL")
    parser.add_argument("input")
    parser.add_argument("--findings",default="findings.jsonl")
    parser.add_argument("--summary",default="summary.json")
    args=parser.parse_args(argv); auditor=Auditor(); seen=set(); counts={}; total=0
    try:
        with open(args.input,encoding="utf-8") as source, open(args.findings,"w",encoding="utf-8") as target:
            for line_no,line in enumerate(source,1):
                if not line.strip(): continue
                raw=json.loads(line); call=CallTranscript.model_validate(raw)
                if call.call_id in seen: raise ValueError(f"duplicate call_id: {call.call_id}")
                seen.add(call.call_id); report=auditor.audit(call)
                for finding in report.findings:
                    target.write(json.dumps(finding.model_dump() if hasattr(finding,"model_dump") else finding.__dict__)+"\n")
                    counts[finding.severity]=counts.get(finding.severity,0)+1; total+=1
        summary={"status":"completed","findings":total,"by_severity":dict(sorted(counts.items()))}
        Path(args.summary).write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary)); return 0
    except (OSError,ValueError) as exc:
        print(f"audit error: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
