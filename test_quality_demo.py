import unittest
from copy import deepcopy
from quality_demo import SYNTHETIC_CASES, run_quality_checks, validate_case, make_corrected_copy, is_valid_synthetic_id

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

    def test_new_synthetic_case_passes_and_does_not_mutate_input(self):
        case = deepcopy(SYNTHETIC_CASES[0])
        case["employee_id"] = "CASE101"
        before = repr(case)
        self.assertEqual(validate_case(case), [])
        self.assertEqual(repr(case), before)

    def test_personal_or_malformed_ids_are_rejected(self):
        self.assertTrue(is_valid_synthetic_id("CASE_101"))
        for value in ("", "A", "Jane Smith", "jane@example.invalid", "CASE 101"):
            self.assertFalse(is_valid_synthetic_id(value))
        case = deepcopy(SYNTHETIC_CASES[0])
        case["employee_id"] = "jane@example.invalid"
        reasons = validate_case(case)
        self.assertTrue(any("Synthetic record ID" in reason for reason in reasons))
        self.assertNotIn("jane@example.invalid", " ".join(reasons))

    def test_out_of_range_skill_or_zero_capacity_is_quarantined(self):
        case = deepcopy(SYNTHETIC_CASES[0])
        case["employee_id"] = "CASE102"
        case["current_skills"]["reporting"] = 6
        case["weekly_learning_hours"] = 0
        reasons = validate_case(case)
        self.assertTrue(any("0 to 5" in reason for reason in reasons))
        self.assertTrue(any("learning hours" in reason for reason in reasons))

    def test_invalid_version_and_email_like_skill_key_are_quarantined_generically(self):
        case = deepcopy(SYNTHETIC_CASES[0])
        case["employee_id"] = "CASE103"
        case["jd_version"] = "person@example.invalid"
        case["current_skills"] = {"person@example.invalid": 2}
        reasons = validate_case(case)
        rendered = " ".join(reasons)
        self.assertTrue(any("JD version" in reason for reason in reasons))
        self.assertTrue(any("skill name" in reason for reason in reasons))
        self.assertNotIn("person@example.invalid", rendered)

    def test_personal_text_cannot_be_used_as_version_or_skill_name(self):
        case = deepcopy(SYNTHETIC_CASES[0])
        case["employee_id"] = "CASE105"
        case["jd_version"] = "Taylor"
        case["target_skills"] = {"Taylor": 4}
        reasons = validate_case(case)
        self.assertTrue(any("JD version" in reason for reason in reasons))
        self.assertTrue(any("Unsupported skill" in reason for reason in reasons))
        self.assertNotIn("Taylor", " ".join(reasons))

if __name__ == "__main__":
    unittest.main()
