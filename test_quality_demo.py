import unittest
from quality_demo import SYNTHETIC_CASES, run_quality_checks, validate_case, make_corrected_copy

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


    def test_missing_jd_correction_passes_on_copy_only(self):
        corrected, description = make_corrected_copy("EMP004")
        self.assertEqual(corrected["jd_version"], "1.0")
        self.assertEqual(validate_case(corrected), [])
        self.assertIn("synthetic version 1.0", description)
        original = next(c for c in SYNTHETIC_CASES if c["employee_id"] == "EMP004")
        self.assertIsNone(original["jd_version"])

    def test_privacy_correction_masks_copy_without_exposing_value(self):
        corrected, description = make_corrected_copy("PII_TEST")
        self.assertEqual(validate_case(corrected), [])
        text = repr(corrected)
        self.assertNotIn("qa.person@example.invalid", text)
        self.assertIn("[REDACTED EMAIL]", text)
        self.assertIn("Masked", description)
        original = next(c for c in SYNTHETIC_CASES if c["employee_id"] == "PII_TEST")
        self.assertIn("qa.person@example.invalid", repr(original))

    def test_only_known_quarantine_cases_can_be_corrected(self):
        with self.assertRaises(ValueError):
            make_corrected_copy("EMP001")

if __name__ == "__main__":
    unittest.main()
