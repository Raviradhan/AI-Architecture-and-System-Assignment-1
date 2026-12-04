import unittest
from copy import deepcopy
from quality_demo import SYNTHETIC_CASES
from plan_demo import build_plan, build_plan_for_case, PLAN_TEMPLATES

class PlanDemoTests(unittest.TestCase):
    def test_all_three_valid_journeys_build_drafts(self):
        for employee_id in ("EMP001", "EMP002", "EMP003"):
            plan = build_plan(employee_id)
            self.assertEqual(plan["status"], "Draft — human review required")
            self.assertEqual(len(plan["modules"]), 2)
            self.assertIn("no model call", plan["generation_method"])

    def test_rubric_weights_and_thresholds_are_complete(self):
        for template in PLAN_TEMPLATES.values():
            for module in template["modules"]:
                self.assertEqual(sum(item["weight_pct"] for item in module["rubric"]), 100)
                self.assertEqual(module["pass_threshold"], 80)
                self.assertTrue(module["evaluation_task"])
                self.assertTrue(module["reviewer_role"])

    def test_prerequisites_only_point_to_earlier_modules(self):
        for template in PLAN_TEMPLATES.values():
            seen = set()
            for module in template["modules"]:
                self.assertTrue(set(module["prerequisites"]).issubset(seen))
                seen.add(module["module_id"])

    def test_quarantined_case_cannot_generate_plan(self):
        with self.assertRaises(ValueError):
            build_plan("EMP004")
        with self.assertRaises(ValueError):
            build_plan("PII_TEST")

    def test_new_synthetic_cases_for_all_journeys_can_build_drafts(self):
        for index, fixture in enumerate(SYNTHETIC_CASES[:3], start=1):
            case = deepcopy(fixture)
            case["employee_id"] = f"CASE10{index}"
            original = repr(case)
            plan = build_plan_for_case(case)
            self.assertEqual(plan["employee_id"], case["employee_id"])
            self.assertEqual(plan["status"], "Draft — human review required")
            self.assertTrue(plan["modules"])
            self.assertEqual(repr(case), original)

    def test_new_quarantined_case_cannot_build_draft(self):
        case = deepcopy(SYNTHETIC_CASES[0])
        case["employee_id"] = "CASE104"
        case["jd_version"] = ""
        with self.assertRaises(ValueError):
            build_plan_for_case(case)

if __name__ == "__main__":
    unittest.main()
