import unittest
from quality_demo import SYNTHETIC_CASES, run_quality_checks, validate_case

class QualityDemoTests(unittest.TestCase):
    def test_demo_outcomes(self):
        results = run_quality_checks()
        self.assertEqual(len(results), 5)
        self.assertEqual(sum(r["status"] == "PASSED" for r in results), 3)
        self.assertEqual(sum(r["status"] == "QUARANTINED" for r in results), 2)

    def test_missing_jd_version_is_quarantined(self):
        result = next(r for r in run_quality_checks() if r["employee_id"] == "EMP004")
        self.assertEqual(result["status"], "QUARANTINED")
        self.assertIn("Missing JD version", result["reasons"])

    def test_email_match_is_generic_and_redacted(self):
        result = next(r for r in run_quality_checks() if r["employee_id"] == "PII_TEST")
        self.assertEqual(result["status"], "QUARANTINED")
        rendered = " ".join(result["reasons"])
        self.assertIn("Possible email-like value", rendered)
        self.assertNotIn("qa.person@example.invalid", rendered)

    def test_gate_does_not_mutate_fixture_data(self):
        before = repr(SYNTHETIC_CASES)
        run_quality_checks()
        self.assertEqual(repr(SYNTHETIC_CASES), before)

if __name__ == "__main__":
    unittest.main()
