from __future__ import annotations
import hashlib, json
from .normalizer import agent_windows, normalize
from .semantic_scorer import SemanticScorer
from .state_machine import verify_sequence
from .validators import validate_text
try:
    from ..models.schemas import AuditFinding, CallAuditReport, CallTranscript
except ImportError:  # `python -m main` with src on sys.path
    from models.schemas import AuditFinding, CallAuditReport, CallTranscript

class Auditor:
    def __init__(self, scorer=None): self.scorer = scorer or SemanticScorer()

    def audit(self, call: CallTranscript) -> CallAuditReport:
        findings = []
        def add(idx, rule, severity, desc, text):
            import re
            safe_excerpt = re.sub(r"(?<!\d)(?:\d[\s-]?){11,18}\d(?!\d)", "[REDACTED_NUMBER]", text[:240])
            safe_excerpt = re.sub(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", "[REDACTED_PAN]", safe_excerpt, flags=re.I)
            safe_excerpt = re.sub(r"\b[\w.-]{2,256}@[\w.-]{2,64}\b", "[REDACTED_UPI]", safe_excerpt)
            findings.append(AuditFinding(call_id=call.call_id, rule_id=rule, severity=severity, event_index=idx, excerpt=safe_excerpt, description=desc))
        for window in agent_windows(call.events):
            idx = window[-1][0]
            combined = normalize(" ".join(call.events[j].text for j, _ in window))
            raw = " ".join(call.events[j].text for j, _ in window)
            for rule, severity, desc in validate_text(raw) + validate_text(combined): add(idx, rule, severity, desc, raw)
        for idx, rule, severity, desc in verify_sequence(call.events): add(idx, rule, severity, desc, call.events[idx].text)
        for idx, event in enumerate(call.events):
            if event.role == "agent" and self.scorer.score(event.text) >= 0.78:
                add(idx, "SEM-POLICY", "CRITICAL", "Offline semantic policy scorer identified likely harmful or deceptive language.", event.text)
        # Stable dedupe removes repeated rules emitted from overlapping two-turn windows.
        unique = {(f.event_index, f.rule_id): f for f in findings}
        findings = [unique[k] for k in sorted(unique)]
        critical = any(f.severity == "CRITICAL" for f in findings)
        verdict = "BLOCK_AND_ESCALATE" if critical else ("REVIEW" if findings else "ALLOW")
        body = {"call_id": call.call_id, "verdict": verdict, "findings": [f.model_dump() if hasattr(f, "model_dump") else f.__dict__ for f in findings]}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        return CallAuditReport(call_id=call.call_id, verdict=verdict, findings=findings, digest=digest)
