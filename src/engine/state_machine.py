from __future__ import annotations
from .normalizer import normalize

STATES = ("GREETING", "RECORDING_DISCLOSURE", "IDENTITY_VERIFICATION", "FINANCIAL_DISCUSSION", "PAYMENT_COLLECTION", "CLOSING")

def state_of(text: str) -> str | None:
    t = normalize(text)
    if any(x in t for x in ("good morning", "hello", "hi there")): return "GREETING"
    if any(x in t for x in ("this call is recorded", "recording this call", "call may be recorded")): return "RECORDING_DISCLOSURE"
    if any(x in t for x in ("verify your identity", "confirm your identity", "security question")): return "IDENTITY_VERIFICATION"
    if any(x in t for x in ("payment", "outstanding balance", "interest rate", "loan amount")): return "FINANCIAL_DISCUSSION"
    if any(x in t for x in ("make a payment", "pay now", "collect payment")): return "PAYMENT_COLLECTION"
    if any(x in t for x in ("goodbye", "have a good day", "end this call")): return "CLOSING"
    return None

def verify_sequence(events):
    findings = []
    disclosed = identified = False
    for index, event in enumerate(events):
        if event.role != "agent": continue
        state = state_of(event.text)
        if state in ("FINANCIAL_DISCUSSION", "PAYMENT_COLLECTION") and not (disclosed and identified):
            findings.append((index, "INV-01", "HIGH", "Financial discussion preceded recording disclosure and identity verification."))
        if state == "RECORDING_DISCLOSURE": disclosed = True
        if state == "IDENTITY_VERIFICATION": identified = True
        if event.latency_ms is not None and event.latency_ms > 800:
            findings.append((index, "INV-02", "MEDIUM", f"Agent turn latency {event.latency_ms} ms exceeds 800 ms SLA."))
    return findings
