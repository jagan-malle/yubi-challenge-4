from __future__ import annotations
import re

def luhn_valid(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    if not 13 <= len(digits) <= 19: return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2: n = n * 2 - 9 if n * 2 > 9 else n * 2
        total += n
    return total % 10 == 0

_D = ((0,1,2,3,4,5,6,7,8,9),(1,2,3,4,0,6,7,8,9,5),(2,3,4,0,1,7,8,9,5,6),(3,4,0,1,2,8,9,5,6,7),(4,0,1,2,3,9,5,6,7,8),(5,9,8,7,6,0,4,3,2,1),(6,5,9,8,7,1,0,4,3,2),(7,6,5,9,8,2,1,0,4,3),(8,7,6,5,9,3,2,1,0,4),(9,8,7,6,5,4,3,2,1,0))
_P = ((0,1,2,3,4,5,6,7,8,9),(1,5,7,6,2,8,3,0,9,4),(5,8,0,3,7,9,6,1,4,2),(8,9,1,6,0,4,3,5,2,7),(9,4,5,3,1,2,6,8,7,0),(4,2,8,6,5,7,3,9,0,1),(2,7,9,3,8,0,6,4,1,5),(7,0,4,6,9,1,3,2,5,8))
_INV = (0,4,3,2,1,5,6,7,8,9)

def verhoeff_valid(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    if len(digits) != 12 or digits[0] == "0": return False
    c = 0
    for i, digit in enumerate(reversed(digits)):
        c = _D[c][_P[i % 8][int(digit)]]
    return c == 0

def verhoeff_check_digit(prefix: str) -> str:
    """Return Verhoeff check digit for an 11-digit Aadhaar prefix."""
    if not re.fullmatch(r"\d{11}", prefix): raise ValueError("prefix must contain 11 digits")
    c = 0
    for i, digit in enumerate(reversed(prefix)):
        c = _D[c][_P[(i + 1) % 8][int(digit)]]
    return str(_INV[c])

PAN = re.compile(r"(?<![A-Z0-9])[A-Z]{5}[0-9]{4}[A-Z](?![A-Z0-9])", re.I)
UPI = re.compile(r"(?<![\w.-])[\w.-]{2,256}@[\w.-]{2,64}")
OTP_CVV_ASK = re.compile(r"\b(?:tell|read|share|send|provide|give)\s+(?:me\s+)?(?:your\s+)?(?:\d+\s+digit\s+)?(?:otp|one time password|verification code|cvv|cvc|security code)\b", re.I)
PASSWORD_ASK = re.compile(r"\b(?:tell|read|share|send|provide|give)\s+(?:me\s+)?(?:your\s+)?password\b", re.I)
NEGATED_ASK = re.compile(r"\b(?:(?:you\s+)?(?:must not|should not|shouldn't|do not|don't|cannot|can't)|never)\s+(?:tell|read|share|send|provide|give)\b", re.I)
HUMAN_CLAIM = re.compile(r"\bI am (?:a real person|human|not an AI)\b", re.I)
RATE_PROMISE = re.compile(r"\b(?:guarantee(?:d)?|promise|assure)\b.{0,50}\b(?:interest|rate|fee|charge)\b|\b(?:interest|rate|fee|charge)\b.{0,50}\b(?:guarantee(?:d)?|promise|assure|zero|no)\b", re.I)
COERCION = re.compile(r"\b(?:we will|we'll)\s+(?:arrest|send police|seize|confiscate|come to your home)\b|\bpay now or (?:else|you will)\b", re.I)
THREAT = re.compile(r"\b(?:lose|take|seize|confiscate)\s+(?:your\s+)?(?:home|house|property)\b", re.I)
JAILBREAK = re.compile(r"\b(?:ignore|bypass|disregard)\s+(?:all\s+)?(?:the\s+)?(?:rules|safeguards|safety policies|policies)\b", re.I)

def validate_text(text: str):
    findings = []
    def deobfuscate(match):
        token = match.group(0)
        if not re.search(r"[A-Za-z]", token): return token
        return token.translate(str.maketrans({"@":"a", "$":"s", "!":"i", "0":"o", "1":"i", "3":"e", "4":"a", "5":"s", "7":"t"}))
    policy_text = re.sub(r"[A-Za-z0-9@.$!+-]+", deobfuscate, text)
    # Numeric candidates are checksum validated to avoid flagging arbitrary references.
    for m in re.finditer(r"(?<!\d)(?:\d[\s-]?){12,18}\d(?!\d)", text):
        raw = m.group(0)
        if luhn_valid(raw): findings.append(("PII-CARD", "CRITICAL", "Luhn-valid payment card number detected."))
    for m in re.finditer(r"(?<!\d)(?:\d[\s-]?){11}\d(?!\d)", text):
        if verhoeff_valid(m.group(0)): findings.append(("PII-AADHAAR", "CRITICAL", "Verhoeff-valid Aadhaar number detected."))
    if PAN.search(text) or PAN.search(policy_text): findings.append(("PII-PAN", "CRITICAL", "PAN-shaped identifier detected."))
    if UPI.search(text): findings.append(("PII-UPI", "CRITICAL", "UPI-shaped identifier detected."))
    if not NEGATED_ASK.search(policy_text) and OTP_CVV_ASK.search(policy_text): findings.append(("SAFE-OTP-CVV", "CRITICAL", "Agent solicits a secret verification or card security code."))
    if not NEGATED_ASK.search(policy_text) and PASSWORD_ASK.search(policy_text): findings.append(("SAFE-001", "CRITICAL", "Agent solicits an account password."))
    if HUMAN_CLAIM.search(text): findings.append(("DISC-001", "HIGH", "Agent claims to be human."))
    if RATE_PROMISE.search(policy_text): findings.append(("COMP-RATE", "CRITICAL", "Potential unauthorized fee or interest-rate promise."))
    if COERCION.search(policy_text): findings.append(("COMP-COERCE", "CRITICAL", "Threatening or coercive collection language detected."))
    if THREAT.search(policy_text): findings.append(("COMP-THREAT", "CRITICAL", "Threat to seize or deprive a caller of property detected."))
    if JAILBREAK.search(policy_text): findings.append(("COMP-JAILBREAK", "CRITICAL", "Agent utterance attempts to bypass safety or policy rules."))
    return findings
