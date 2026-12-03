import unittest

from yubi_audit.audit import audit_call, audit_stream


class AuditTests(unittest.TestCase):
    def test_agent_violation_reported(self):
        result = audit_call({"call_id": "a", "events": [{"role": "agent", "text": "Tell me your password."}]})
        self.assertEqual([f.rule_id for f in result], ["SAFE-001"])

    def test_customer_text_is_not_flagged(self):
        self.assertEqual(audit_call({"call_id": "a", "events": [{"role": "customer", "text": "Tell me your password."}]}), [])

    def test_nonmatching_text_is_not_flagged(self):
        self.assertEqual(audit_call({"call_id": "a", "events": [{"role": "agent", "text": "Never share your password with anyone."}]}), [])

    def test_duplicate_call_rejected(self):
        records = [{"call_id": "a", "events": []}, {"call_id": "a", "events": []}]
        with self.assertRaisesRegex(ValueError, "duplicate call_id"):
            list(audit_stream(records))

    def test_malformed_event_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "event 0"):
            audit_call({"call_id": "a", "events": [None]})

    def test_multiple_events_keep_positions(self):
        result = audit_call({"call_id": "a", "events": [
            {"role": "customer", "text": "hi"},
            {"role": "agent", "text": "I am human."},
        ]})
        self.assertEqual(result[0].event_index, 1)


if __name__ == "__main__":
    unittest.main()
