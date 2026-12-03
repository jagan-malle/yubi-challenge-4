"""Strict input/output models; Pydantic v2 is used in the pinned deployment."""
from __future__ import annotations

try:
    from typing import Literal
    from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

    class Turn(BaseModel):
        model_config = ConfigDict(extra="forbid", strict=True)
        role: Literal["agent", "customer"]
        text: StrictStr
        latency_ms: StrictInt | None = Field(default=None, ge=0)

    class CallTranscript(BaseModel):
        model_config = ConfigDict(extra="forbid", strict=True)
        call_id: StrictStr = Field(min_length=1)
        events: list[Turn]

    class AuditFinding(BaseModel):
        model_config = ConfigDict(extra="forbid")
        call_id: str
        rule_id: str
        severity: str
        event_index: int
        excerpt: str
        description: str

    class CallAuditReport(BaseModel):
        model_config = ConfigDict(extra="forbid")
        call_id: str
        verdict: str
        findings: list[AuditFinding]
        digest: str

    class BatchSummary(BaseModel):
        model_config = ConfigDict(extra="forbid")
        processed: int
        quarantined: int
        findings: int
        verdict_counts: dict[str, int]
except ImportError:  # Lightweight source-tree fallback for restricted development hosts.
    from dataclasses import dataclass, field

    @dataclass
    class Turn:
        role: str
        text: str
        latency_ms: int | None = None

    @dataclass
    class CallTranscript:
        call_id: str
        events: list[Turn]

        @classmethod
        def model_validate(cls, raw):
            if set(raw) != {"call_id", "events"} or not isinstance(raw["call_id"], str) or not raw["call_id"] or not isinstance(raw["events"], list):
                raise ValueError("invalid transcript schema")
            turns = []
            for event in raw["events"]:
                if not isinstance(event, dict) or set(event) - {"role", "text", "latency_ms"} or not isinstance(event.get("role"), str) or not isinstance(event.get("text"), str):
                    raise ValueError("invalid event schema")
                latency = event.get("latency_ms")
                if latency is not None and (type(latency) is not int or latency < 0):
                    raise ValueError("latency_ms must be a nonnegative integer")
                if event["role"] not in {"agent", "customer"}:
                    raise ValueError("unsupported role")
                turns.append(Turn(event["role"], event["text"], latency))
            return cls(raw["call_id"], turns)

    @dataclass
    class AuditFinding:
        call_id: str
        rule_id: str
        severity: str
        event_index: int
        excerpt: str
        description: str

        def model_dump(self): return self.__dict__.copy()

    @dataclass
    class CallAuditReport:
        call_id: str
        verdict: str
        findings: list[AuditFinding]
        digest: str

    @dataclass
    class BatchSummary:
        processed: int
        quarantined: int
        findings: int
        verdict_counts: dict[str, int] = field(default_factory=dict)
