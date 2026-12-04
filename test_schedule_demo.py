import unittest
from plan_demo import build_plan
from schedule_demo import calculate_what_if, calculate_what_if_with_overrides

class ScheduleDemoTests(unittest.TestCase):
    def test_no_capacity_loss_keeps_baseline_weeks(self):
        result = calculate_what_if(build_plan("EMP001"), 1, 0, "No capacity loss")
        self.assertEqual([row["revised_week"] for row in result["rows"]], [1, 2])
        self.assertEqual(result["total_delay_weeks"], 0)
        self.assertTrue(result["prerequisites_preserved"])

    def test_week_one_disruption_cascades_to_dependent_module(self):
        result = calculate_what_if(build_plan("EMP001"), 1, 4, "Urgent support block")
        self.assertEqual([row["revised_week"] for row in result["rows"]], [2, 3])
        self.assertEqual(result["total_delay_weeks"], 1)
        self.assertTrue(result["prerequisites_preserved"])

    def test_week_two_disruption_moves_only_second_module(self):
        result = calculate_what_if(build_plan("EMP002"), 2, 4, "Urgent support block")
        self.assertEqual([row["revised_week"] for row in result["rows"]], [1, 3])
        self.assertTrue(result["prerequisites_preserved"])

    def test_small_loss_does_not_move_modules_that_still_fit(self):
        result = calculate_what_if(build_plan("EMP003"), 1, 2, "Team workshop")
        self.assertEqual([row["revised_week"] for row in result["rows"]], [1, 2])

    def test_input_plan_is_not_mutated(self):
        plan = build_plan("EMP001")
        before = repr(plan)
        calculate_what_if(plan, 1, 4)
        self.assertEqual(repr(plan), before)

    def test_invalid_capacity_loss_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_what_if(build_plan("EMP001"), 1, 7)


    def test_two_week_crunch_delays_modules_and_dependents(self):
        result = calculate_what_if_with_overrides(build_plan("EMP001"), {1: 1.5, 2: 1.5}, "Two-week crunch")
        self.assertEqual([row["revised_week"] for row in result["rows"]], [3, 4])
        self.assertEqual(result["capacity_overrides"], {1: 1.5, 2: 1.5})
        self.assertTrue(result["prerequisites_preserved"])

    def test_invalid_weekly_overrides_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_what_if_with_overrides(build_plan("EMP001"), {0: 1.5})
        with self.assertRaises(ValueError):
            calculate_what_if_with_overrides(build_plan("EMP001"), {1: 7})

if __name__ == "__main__":
    unittest.main()
