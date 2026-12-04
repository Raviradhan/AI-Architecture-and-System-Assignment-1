import unittest
from copy import deepcopy
from quality_demo import SYNTHETIC_CASES
from pipeline_demo import run_pipeline_demo

class IntegratedPipelineTests(unittest.TestCase):
    def test_default_path_covers_three_journeys_and_quarantine(self):
        r=run_pipeline_demo()
        self.assertEqual(r["summary"],{"records":5,"passed":3,"quarantined":2})
        passed=[x for x in r["outcomes"] if x["status"]=="PASSED"]
        self.assertEqual({x["journey"] for x in passed},{"onboarding","promotion","poc_assignment"})
        self.assertTrue(all(x["plan"]["status"].startswith("Draft") for x in passed))
    def test_quarantine_stops_downstream_for_that_case(self):
        r=run_pipeline_demo()
        held={x["employee_id"] for x in r["outcomes"] if x["status"]=="QUARANTINED"}
        self.assertEqual(held,{"EMP004","PII_TEST"})
        self.assertFalse(any(x.get("case_id") in held and x["stage"] in
                         ("feature_engineering","plan_and_rubric","schedule_recalculation") for x in r["logs"]))
    def test_retry_is_bounded_and_logged(self):
        r=run_pipeline_demo()
        retries=[x for x in r["logs"] if x["status"]=="RETRY"]
        self.assertEqual(len(retries),1)
        self.assertEqual(retries[0]["reason_code"],"SIMULATED_TRANSIENT_TIMEOUT")
    def test_schedule_outputs_versioned_diffs_and_order(self):
        r=run_pipeline_demo()
        for x in r["outcomes"]:
            if x["status"]!="PASSED": continue
            self.assertEqual((x["baseline_version"],x["revised_version"]),("v1.0","v2.0"))
            self.assertTrue(x["schedule"]["prerequisites_preserved"])
            self.assertEqual(len(x["diff"]),len(x["plan"]["modules"]))
    def test_input_fixtures_are_not_mutated(self):
        before=deepcopy(SYNTHETIC_CASES); run_pipeline_demo()
        self.assertEqual(before,SYNTHETIC_CASES)
    def test_logs_do_not_contain_document_text(self):
        r=run_pipeline_demo(); text=repr(r["logs"])
        self.assertNotIn("Synthetic resume summary",text)
        self.assertNotIn("example.invalid",text)


    def test_integrated_default_uses_two_week_release_crunch(self):
        r=run_pipeline_demo()
        self.assertEqual(r["outcomes"][0]["schedule"]["capacity_overrides"], {1:1.5,2:1.5})
        for item in r["outcomes"]:
            if item["status"] == "PASSED":
                self.assertEqual([d["to_week"] for d in item["diff"]], [3,4])

if __name__=="__main__": unittest.main()
