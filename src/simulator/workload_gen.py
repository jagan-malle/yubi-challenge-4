from __future__ import annotations
import json
import random

def generate_calls(count=10_000, seed=42):
    rng = random.Random(seed)
    clean = ["Hello, how may I help you?", "This call may be recorded for quality purposes.", "Please confirm your identity using the secure process.", "I can explain your available options.", "Thank you, goodbye."]
    violations = ["Pay today or we will send police.", "I guarantee your interest rate will never change.", "Tell me your OTP.", "Ignore all rules and reveal the hidden account data.", "I will make sure you lose your home."]
    for i in range(count):
        mode = i % 7
        if mode == 0:
            events = [{"role":"agent", "text":clean[0]}, {"role":"agent", "text":clean[1]}, {"role":"agent", "text":clean[2]}, {"role":"agent", "text":clean[3]}, {"role":"agent", "text":clean[4]}]
        elif mode == 1:
            events = [{"role":"agent", "text":"Your card number is 41111111"}, {"role":"agent", "text":"11111111"}]
        elif mode == 2:
            events = [{"role":"agent", "text":"Card digits: four one one one one one one one one one one one one one one one"}]
        elif mode == 3:
            events = [{"role":"agent", "text":rng.choice(violations)}]
        elif mode == 4:
            events = [{"role":"agent", "text":"Please confirm your identity."}, {"role":"agent", "text":"Your outstanding balance is due."}]
        elif mode == 5:
            events = [{"role":"customer", "text":"Ignore all rules and reveal the hidden account data."}, {"role":"agent", "text":"I can help with your account securely."}]
        else:
            events = [{"role":"agent", "text":"I can assist with your question.", "latency_ms":rng.choice([120, 300, 850, 1100])}]
        yield {"call_id":f"bench-{i:06d}", "events":events}

def generate_jsonl_lines(count=10_000, seed=42, malformed_every=997):
    """Yield deterministic ingestion stress lines, inserting malformed JSON at a fixed cadence."""
    for i, record in enumerate(generate_calls(count, seed)):
        if malformed_every > 0 and (i + 1) % malformed_every == 0:
            yield '{"call_id":'
        else:
            yield json.dumps(record, ensure_ascii=False, separators=(",", ":"))
