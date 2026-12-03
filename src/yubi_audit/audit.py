"""Compatibility API retained for clients of the starter prototype."""
from engine.auditor import Auditor
from models.schemas import CallTranscript

def audit_call(record):
    if isinstance(record, dict) and isinstance(record.get("events"), list):
        for index, event in enumerate(record["events"]):
            if not isinstance(event, dict):
                raise ValueError(f"{record.get('call_id', '<unknown>')}: event {index} must be an object")
    call=CallTranscript.model_validate(record)
    return Auditor().audit(call).findings

def audit_stream(records):
    seen=set()
    for record in records:
        call_id=record.get("call_id") if isinstance(record,dict) else None
        if not isinstance(call_id,str) or not call_id.strip(): raise ValueError("call_id must be a non-empty string")
        if call_id in seen: raise ValueError(f"duplicate call_id: {call_id}")
        seen.add(call_id)
        yield from audit_call(record)
