import unittest
from intake_io import CSV_HEADERS, MAX_UPLOAD_BYTES, MAX_ROWS, make_sample_csv, parse_synthetic_cases_csv
from plan_demo import build_plan_for_case
from schedule_demo import calculate_what_if


class SyntheticCsvIntakeTests(unittest.TestCase):
    def test_sample_template_has_three_passes_and_one_quarantined_row(self):
        result = parse_synthetic_cases_csv(make_sample_csv())
        self.assertEqual(len(CSV_HEADERS), 17)
        self.assertEqual(result["data_rows"], 4)
        self.assertEqual([r["status"] for r in result["records"]], ["PASSED", "PASSED", "PASSED", "QUARANTINED"])
        self.assertEqual(result["import_issues"], [])
        self.assertEqual(result["records"][0]["case"]["documents"]["job_description"], "Fictional analyst role, version 1.0.")

    def test_csv_upload_can_be_edited_and_reimported(self):
        text = make_sample_csv().replace("CASE101", "CASE201").replace("reporting=2;handoffs=1", "reporting=3;handoffs=2", 1)
        result = parse_synthetic_cases_csv(text)
        self.assertEqual(result["records"][0]["case"]["employee_id"], "CASE201")
        self.assertEqual(result["records"][0]["case"]["current_skills"], {"reporting": 3, "handoffs": 2})

    def test_protected_duplicate_ids_are_skipped_without_echoing_id(self):
        result = parse_synthetic_cases_csv(make_sample_csv(), existing_ids={"CASE101"})
        self.assertEqual(len(result["records"]), 3)
        self.assertTrue(any("duplicate or protected" in issue for issue in result["import_issues"]))
        self.assertNotIn("CASE101", " ".join(result["import_issues"]))

    def test_duplicate_rows_and_bad_ids_are_skipped_without_echoing_values(self):
        text = make_sample_csv().replace("CASE102", "CASE101").replace("CASE103", "name@example.invalid")
        result = parse_synthetic_cases_csv(text)
        self.assertTrue(any("duplicate or protected" in issue for issue in result["import_issues"]))
        self.assertTrue(any("invalid synthetic ID" in issue for issue in result["import_issues"]))
        self.assertNotIn("name@example.invalid", " ".join(result["import_issues"]))

    def test_invalid_required_fields_become_quarantined(self):
        text = make_sample_csv().replace("1.0,6,reporting=2", ",6,reporting=2", 1)
        result = parse_synthetic_cases_csv(text)
        self.assertEqual(result["records"][0]["status"], "QUARANTINED")
        self.assertIn("Missing JD version", result["records"][0]["reasons"])

    def test_header_mismatch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "columns do not match"):
            parse_synthetic_cases_csv("id,journey\nCASE1,onboarding\n")

    def test_empty_and_non_utf8_files_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            parse_synthetic_cases_csv(b"")
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            parse_synthetic_cases_csv(b"\xff\xfe")

    def test_upload_size_and_row_caps_are_enforced(self):
        with self.assertRaisesRegex(ValueError, "1 MB"):
            parse_synthetic_cases_csv(b"x" * (MAX_UPLOAD_BYTES + 1))
        one_row = make_sample_csv().splitlines()[0] + "\n" + make_sample_csv().splitlines()[1] + "\n"
        many = make_sample_csv().splitlines()[0] + "\n" + "\n".join([make_sample_csv().splitlines()[1]] * (MAX_ROWS + 1))
        with self.assertRaisesRegex(ValueError, "more than"):
            parse_synthetic_cases_csv(many)


    def test_passing_csv_rows_flow_to_draft_plans_and_schedule_what_if(self):
        result = parse_synthetic_cases_csv(make_sample_csv())
        passing = [record for record in result["records"] if record["status"] == "PASSED"]
        self.assertEqual(len(passing), 3)
        for record in passing:
            plan = build_plan_for_case(record["case"])
            scenario = calculate_what_if(plan, event_week=1, capacity_loss_hours=2)
            self.assertEqual(plan["status"], "Draft — human review required")
            self.assertTrue(scenario["prerequisites_preserved"])

if __name__ == "__main__":
    unittest.main()
