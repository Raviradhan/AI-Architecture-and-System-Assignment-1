import unittest
from datetime import datetime, timezone, timedelta
from audit_demo import make_audit_event, append_audit_event

class AuditDemoTests(unittest.TestCase):
    def test_event_has_utc_timestamp_and_only_safe_fields(self):
        timestamp = datetime(2026, 12, 4, 12, 0, tzinfo=timezone(timedelta(hours=-5)))
        event = make_audit_event("Quality checks run", "5 synthetic fixtures", "3 passed; 2 quarantined", timestamp)
        self.assertEqual(event["timestamp_utc"], "2026-12-04T17:00:00Z")
        self.assertEqual(set(event), {"timestamp_utc", "action", "item", "result"})
        self.assertNotIn("note", event)

    def test_append_preserves_event_order(self):
        events = []
        first = append_audit_event(events, "Run", "fixtures", "complete")
        second = append_audit_event(events, "Review", "EMP004", "held")
        self.assertEqual(events, [first, second])

    def test_rejects_naive_timestamp_and_empty_fields(self):
        with self.assertRaises(ValueError):
            make_audit_event("Run", "fixtures", "complete", datetime(2026, 1, 1))
        with self.assertRaises(ValueError):
            make_audit_event("", "fixtures", "complete")

if __name__ == "__main__":
    unittest.main()
