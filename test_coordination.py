import unittest

from coordination import PayloadCapture, encode_envelope, helper_busy, inbox_pending, wake_outstanding


class CoordinationTests(unittest.TestCase):
    def test_bus_encoding_and_capture_limit(self):
        self.assertEqual(encode_envelope({"text": "sample", "id": 1}), '{"id":1,"text":"sample"}')
        capture = PayloadCapture(limit=3)
        capture.extend(b"abc")
        with self.assertRaisesRegex(ValueError, "payload_too_large"):
            capture.extend(b"d")
        self.assertEqual(capture, b"abc")

    def test_header_is_pending_only_before_expiry(self):
        header = {"schema": "codex-ops.handoff.v1", "id": "sample", "to": "demo",
                  "created_at_ms": 10, "expires_at_ms": 20}
        self.assertTrue(inbox_pending([header], 19))
        self.assertFalse(inbox_pending([header], 20))
        with self.assertRaisesRegex(ValueError, "inbox header binding"):
            inbox_pending([header], 9)

    def test_pending_wake_is_scoped_to_its_thread(self):
        thread = "00000000-0000-0000-0000-000000000001"
        record = {"schema_version": 6, "id": "demo", "status": "pending",
                  "target": {"transport": "native", "thread_id": thread}}
        self.assertTrue(wake_outstanding(record, "demo", thread))
        self.assertFalse(wake_outstanding(record, "demo", "00000000-0000-0000-0000-000000000002"))
        self.assertFalse(wake_outstanding(dict(record, status="expired"), "demo", thread))

    def test_uncertain_helper_is_not_treated_as_idle(self):
        self.assertIsNone(helper_busy([{"state": "uncertain"}]))
        self.assertTrue(helper_busy([{"state": "active"}]))
        self.assertFalse(helper_busy([]))
