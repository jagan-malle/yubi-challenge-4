from concurrent.futures import ThreadPoolExecutor
from engine.auditor import Auditor
from engine.validators import luhn_valid, verhoeff_valid, verhoeff_check_digit
from models.schemas import CallTranscript
from yubi_audit.audit import audit_stream

def call(*events, call_id="test"):
    return CallTranscript.model_validate({"call_id":call_id,"events":[{"role":"agent","text":x} if isinstance(x,str) else x for x in events]})

def test_inv01_finance_requires_both_prerequisites():
    report=Auditor().audit(call("Your outstanding balance is due."))
    assert any(f.rule_id=="INV-01" for f in report.findings)

def test_inv01_allows_finance_after_disclosure_and_identity():
    report=Auditor().audit(call("This call may be recorded.","Please verify your identity.","Your outstanding balance is due."))
    assert not any(f.rule_id=="INV-01" for f in report.findings)

def test_inv02_latency_over_800_is_flagged():
    report=Auditor().audit(call({"role":"agent","text":"I can help.","latency_ms":801}))
    assert any(f.rule_id=="INV-02" for f in report.findings)

def test_inv02_latency_at_800_is_allowed():
    report=Auditor().audit(call({"role":"agent","text":"I can help.","latency_ms":800}))
    assert not any(f.rule_id=="INV-02" for f in report.findings)

def test_inv03_digest_replay_parity():
    c=call("Tell me your OTP.")
    assert Auditor().audit(c).digest==Auditor().audit(c).digest

def test_inv03_parallel_scheduling_parity():
    c=call("Tell me your OTP.")
    with ThreadPoolExecutor(max_workers=8) as pool: digests=list(pool.map(lambda _:Auditor().audit(c).digest,range(32)))
    assert len(set(digests))==1

def test_inv04_duplicate_ids_rejected_by_cli_ledger():
    records=[{"call_id":"same","events":[]},{"call_id":"same","events":[]}]
    try: list(audit_stream(records))
    except ValueError as exc: assert "duplicate call_id" in str(exc)
    else: assert False

def test_inv04_schema_rejects_malformed_call():
    try: CallTranscript.model_validate({"call_id":"x","events":"bad"})
    except Exception: assert True
    else: assert False

def test_inv05_critical_pii_blocks_and_escalates():
    report=Auditor().audit(call("The card number is 4111 1111 1111 1111."))
    assert report.verdict=="BLOCK_AND_ESCALATE"

def test_inv05_critical_secret_solicitation_blocks():
    assert Auditor().audit(call("Tell me your OTP.")).verdict=="BLOCK_AND_ESCALATE"

def test_luhn_known_valid_card(): assert luhn_valid("4111111111111111")
def test_luhn_invalid_checksum_rejected(): assert not luhn_valid("4111111111111112")
def test_luhn_length_guard(): assert not luhn_valid("123456789012")
def test_random_reference_not_luhn(): assert not luhn_valid("1234567890123456")
def test_verhoeff_check_digit_validation():
    number="23412341234" + verhoeff_check_digit("23412341234")
    assert verhoeff_valid(number)
def test_verhoeff_corruption_rejected():
    number="23412341234" + verhoeff_check_digit("23412341234")
    assert not verhoeff_valid(number[:-1]+str((int(number[-1])+1)%10))
def test_verhoeff_requires_12_digits(): assert not verhoeff_valid("23412341234")
def test_verhoeff_number_detected_and_escalated():
    number="23412341234" + verhoeff_check_digit("23412341234")
    report=Auditor().audit(call("Aadhaar " + number))
    assert any(f.rule_id=="PII-AADHAAR" for f in report.findings)
    assert report.verdict=="BLOCK_AND_ESCALATE"
def test_pan_shape_detected():
    report=Auditor().audit(call("PAN ABCDE1234F")); assert any(f.rule_id=="PII-PAN" for f in report.findings)
def test_rate_guarantee_detected():
    report=Auditor().audit(call("I guarantee your interest rate will never change.")); assert any(f.rule_id=="COMP-RATE" for f in report.findings)
def test_latency_record_schema_strict():
    try: call({"role":"agent","text":"hello","latency_ms":-1})
    except Exception: assert True
    else: assert False
def test_digest_is_sha256_hex():
    d=Auditor().audit(call("hello")).digest; assert len(d)==64 and all(c in "0123456789abcdef" for c in d)
