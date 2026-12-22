import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "engram_v3_8_save_receipt.py"
SPEC = importlib.util.spec_from_file_location("engram_v3_8_save_receipt", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class EngramV38SaveReceiptTests(unittest.TestCase):
    def encoded(self, value):
        return json.dumps(value, separators=(",", ":")).encode()

    def test_save_accepts_only_exact_committed_envelope(self):
        receipt = MODULE.normalize_save(201, b'{"id":41,"status":"saved"}')
        self.assertEqual(receipt, MODULE.SaveReceipt("committed", 41, False))
        for body in (
            b'{"id":41,"status":"committed"}',
            b'{"id":41,"status":"saved","extra":true}',
        ):
            self.assertEqual(MODULE.normalize_save(201, body).state, "unavailable")
        self.assertEqual(
            MODULE.normalize_save(201, b'{"status":"saved","id":41}'),
            MODULE.SaveReceipt("committed", 41, False),
        )
        with self.assertRaises(MODULE.ReceiptError):
            MODULE.normalize_save(201, b'{"id":true,"status":"saved"}')

    def test_save_failure_never_authorizes_retry(self):
        for status in (400, 409, 410, 500, 502):
            receipt = MODULE.normalize_save(status, b'{"error":"failed"}')
            self.assertEqual(receipt, MODULE.SaveReceipt("unavailable", None, False))

    def test_save_result_accepts_exact_committed_envelope(self):
        receipt = MODULE.normalize_save_result(200, b'{"id":41,"status":"committed"}')
        self.assertEqual(receipt, MODULE.SaveReceipt("committed", 41, False))

    def test_not_found_receipt_is_pending_not_absent_or_retryable(self):
        receipt = MODULE.normalize_save_result(
            404,
            b'{"error":"no committed result found for operation_id","code":"observation_save_result_not_found"}',
        )
        self.assertEqual(receipt, MODULE.SaveReceipt("pending", None, False))

    def test_expired_receipt_is_terminal(self):
        receipt = MODULE.normalize_save_result(410, b'{"error":"operation expired"}')
        self.assertEqual(receipt, MODULE.SaveReceipt("expired", None, False))

    def test_ambiguous_or_changed_errors_fail_unavailable(self):
        cases = (
            (404, {"error": "missing"}),
            (404, {"error": "missing", "code": "other"}),
            (410, {"error": "expired", "code": "new"}),
            (500, {"error": "store failed"}),
        )
        for status, value in cases:
            self.assertEqual(
                MODULE.normalize_save_result(status, self.encoded(value)),
                MODULE.SaveReceipt("unavailable", None, False),
            )

    def test_malformed_identity_and_json_fail_closed(self):
        for body in (
            b'{"id":0,"status":"committed"}',
            b'{"id":1.0,"status":"committed"}',
            b'{"id":1,"id":2,"status":"committed"}',
            b'[1]',
            b'{"id":NaN,"status":"committed"}',
            b'{} trailing',
            b'\xff',
        ):
            with self.assertRaises(MODULE.ReceiptError):
                MODULE.normalize_save_result(200, body)

    def test_empty_and_oversized_responses_fail_closed(self):
        for body in (b"", b"{" + b" " * MODULE.MAX_RESPONSE_BYTES + b"}"):
            with self.assertRaises(MODULE.ReceiptError):
                MODULE.normalize_save_result(200, body)


if __name__ == "__main__":
    unittest.main()
