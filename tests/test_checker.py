"""Tests for ClinicQueue."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEPARTMENTS,
    DEMO_CLINICS,
    TRIAGE_GUIDANCE,
    TRIAGE_LEVELS,
    best_arrival_time,
    estimate_wait,
    format_wait,
    normalise_department,
    normalise_triage,
    queue_number_for,
    search_queues,
    triage_guidance,
    verdict_for_wait,
)

HERE = Path(__file__).parent.parent

ALLOWED_AREAS = {"Keffi", "Abuja", "Lafia", "Makurdi"}


class TestDepartmentNormalisation(unittest.TestCase):
    def test_canonical_departments_accepted(self):
        for key in DEPARTMENTS:
            self.assertEqual(normalise_department(key), key)

    def test_aliases_accepted(self):
        self.assertEqual(normalise_department("GOPD"),
                         "general outpatient")
        self.assertEqual(normalise_department("opd"), "general outpatient")
        self.assertEqual(normalise_department("A&E"), "emergency")
        self.assertEqual(normalise_department("children"), "paediatrics")
        self.assertEqual(normalise_department("Lab"), "laboratory")
        self.assertEqual(normalise_department("Dentist"), "dental")

    def test_invalid_department_raises(self):
        for bad in ("", "maternity ward", "dialysis", "VIP", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    normalise_department(bad)


class TestTriageNormalisation(unittest.TestCase):
    def test_canonical_levels_accepted(self):
        for key in TRIAGE_LEVELS:
            self.assertEqual(normalise_triage(key), key)

    def test_aliases_accepted(self):
        self.assertEqual(normalise_triage("critical"), "emergency")
        self.assertEqual(normalise_triage("serious"), "urgent")
        self.assertEqual(normalise_triage("check-up"), "routine")

    def test_invalid_triage_raises(self):
        for bad in ("", "mild", "deadly", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    normalise_triage(bad)


class TestDemoData(unittest.TestCase):
    def test_demo_list_has_nine_clinics(self):
        self.assertEqual(len(DEMO_CLINICS), 9)

    def test_demo_list_has_thirty_one_department_queues(self):
        total = sum(len(c.departments) for c in DEMO_CLINICS)
        self.assertEqual(total, 31)

    def test_every_demo_clinic_is_labelled_demo(self):
        for clinic in DEMO_CLINICS:
            with self.subTest(name=clinic.name):
                self.assertIn("(DEMO)", clinic.name)

    def test_demo_areas_are_plausible_nigerian_towns(self):
        for clinic in DEMO_CLINICS:
            with self.subTest(name=clinic.name):
                self.assertIn(clinic.area, ALLOWED_AREAS)

    def test_demo_departments_are_known_keys(self):
        for clinic in DEMO_CLINICS:
            for dept in clinic.departments:
                with self.subTest(name=clinic.name, dept=dept.name):
                    self.assertIn(dept.name, DEPARTMENTS)

    def test_demo_figures_are_non_negative(self):
        for clinic in DEMO_CLINICS:
            for dept in clinic.departments:
                self.assertGreaterEqual(dept.queue_length, 0)
                self.assertGreater(dept.avg_consult_minutes, 0)
                self.assertGreaterEqual(dept.currently_serving, 0)

    def test_every_demo_clinic_has_a_general_outpatient_queue(self):
        for clinic in DEMO_CLINICS:
            names = [d.name for d in clinic.departments]
            self.assertIn("general outpatient", names)

    def test_demo_data_has_varied_queue_lengths(self):
        lengths = [d.queue_length for c in DEMO_CLINICS
                   for d in c.departments]
        self.assertTrue(any(length <= 5 for length in lengths))
        self.assertTrue(any(length >= 20 for length in lengths))


class TestWaitEstimate(unittest.TestCase):
    def test_estimate_wait_is_queue_times_consult(self):
        self.assertEqual(estimate_wait(18, 10), 180)
        self.assertEqual(estimate_wait(0, 10), 0)
        self.assertEqual(estimate_wait(3, 10), 30)

    def test_negative_queue_length_raises(self):
        with self.assertRaises(ValueError):
            estimate_wait(-1, 10)

    def test_negative_consult_time_raises(self):
        with self.assertRaises(ValueError):
            estimate_wait(5, -10)

    def test_format_wait(self):
        self.assertEqual(format_wait(0), "0m")
        self.assertEqual(format_wait(45), "45m")
        self.assertEqual(format_wait(60), "1h 00m")
        self.assertEqual(format_wait(125), "2h 05m")
        self.assertEqual(format_wait(180), "3h 00m")


class TestVerdicts(unittest.TestCase):
    def test_short_under_30_minutes(self):
        verdict, _reason = verdict_for_wait(25)
        self.assertEqual(verdict, "SHORT")

    def test_moderate_from_30_to_120_minutes(self):
        for wait in (30, 60, 120):
            verdict, _reason = verdict_for_wait(wait)
            self.assertEqual(verdict, "MODERATE")

    def test_long_over_120_minutes(self):
        verdict, _reason = verdict_for_wait(180)
        self.assertEqual(verdict, "LONG")


class TestQueueNumbers(unittest.TestCase):
    def test_unity_gopd_number_and_position(self):
        # Unity GOPD: serving 42, 18 waiting -> number 61, position 19.
        dept = DEMO_CLINICS[0].departments[0]
        self.assertEqual(queue_number_for(dept), (61, 19))

    def test_greenfield_gopd_number_and_position(self):
        # Greenfield GOPD: serving 9, 3 waiting -> number 13, position 4.
        dept = DEMO_CLINICS[2].departments[0]
        self.assertEqual(queue_number_for(dept), (13, 4))


class TestBestArrival(unittest.TestCase):
    def test_unity_best_arrival_uses_opening_and_peak(self):
        self.assertEqual(
            best_arrival_time(DEMO_CLINICS[0]),
            "Arrive at opening (08:00) for an early number, or after "
            "10:00 once the 08:00–10:00 peak has cleared. "
            "Clinic hours (DEMO): 08:00–16:00."
        )


class TestTriageGuidance(unittest.TestCase):
    def test_each_level_has_all_four_guidance_fields(self):
        for level in TRIAGE_LEVELS:
            guidance = triage_guidance(level)
            for field in ("which_queue", "when_to_arrive",
                          "what_to_bring", "note"):
                self.assertIn(field, guidance)
                self.assertTrue(guidance[field])

    def test_emergency_guidance_says_go_now(self):
        guidance = triage_guidance("emergency")
        self.assertIn("Emergency queue", guidance["which_queue"])
        self.assertIn("Now", guidance["when_to_arrive"])

    def test_routine_guidance_points_at_general_outpatient(self):
        guidance = triage_guidance("routine")
        self.assertIn("General Outpatient", guidance["which_queue"])

    def test_guidance_lookup_matches_stored_table(self):
        for level in TRIAGE_LEVELS:
            self.assertEqual(triage_guidance(level),
                             dict(TRIAGE_GUIDANCE[level]))

    def test_invalid_triage_guidance_raises(self):
        with self.assertRaises(ValueError):
            triage_guidance("mild")


class TestSearchFilters(unittest.TestCase):
    def test_gopd_search_returns_nine_sorted_by_wait(self):
        result = search_queues(department="general outpatient")
        names = [r.clinic.name for r in result.results]
        self.assertEqual(names, [
            "Greenfield Health Centre (DEMO)",
            "Harmony Community Clinic (DEMO)",
            "New Dawn Clinic (DEMO)",
            "Graceview Specialist Hospital (DEMO)",
            "Unity Care Hospital (DEMO)",
            "Sunrise Medical Centre (DEMO)",
            "Mercy Gate Hospital (DEMO)",
            "Lifeline Specialist Hospital (DEMO)",
            "Hopewell General Hospital (DEMO)",
        ])
        waits = [r.wait_minutes for r in result.results]
        self.assertEqual(waits, [30, 50, 70, 110, 180, 200, 220, 320, 360])

    def test_hospital_name_substring_match(self):
        result = search_queues(hospital="unity care")
        self.assertEqual(result.total, 4)
        self.assertTrue(all("Unity" in r.clinic.name
                            for r in result.results))

    def test_area_match_returns_all_clinics_in_area(self):
        result = search_queues(hospital="keffi")
        self.assertEqual(result.total, 10)

    def test_department_alias_search(self):
        result = search_queues(department="gopd")
        self.assertEqual(result.total, 9)

    def test_emergency_search_sorted_by_wait(self):
        result = search_queues(department="emergency")
        names = [r.clinic.name for r in result.results]
        self.assertEqual(names, [
            "Graceview Specialist Hospital (DEMO)",
            "Unity Care Hospital (DEMO)",
            "Mercy Gate Hospital (DEMO)",
            "Lifeline Specialist Hospital (DEMO)",
        ])

    def test_hospital_and_department_combined(self):
        result = search_queues(hospital="unity care",
                               department="paediatrics")
        self.assertEqual(result.total, 1)
        item = result.results[0]
        self.assertEqual(item.wait_minutes, 108)
        self.assertEqual(item.your_number, 37)
        self.assertEqual(item.position, 10)
        self.assertEqual(item.verdict, "MODERATE")

    def test_no_match_returns_empty_with_advice(self):
        result = search_queues(hospital="nowhere")
        self.assertEqual(result.results, [])
        self.assertEqual(result.total, 0)
        self.assertIn("No DEMO clinic", result.advice[0])

    def test_unfiltered_search_returns_every_queue(self):
        result = search_queues()
        self.assertEqual(result.total, 31)

    def test_invalid_department_raises(self):
        with self.assertRaises(ValueError):
            search_queues(department="dialysis")

    def test_invalid_triage_raises(self):
        with self.assertRaises(ValueError):
            search_queues(triage="mild")

    def test_triage_guidance_included_in_advice(self):
        result = search_queues(department="general outpatient",
                               triage="routine")
        self.assertTrue(result.advice[0].startswith("Triage (Routine):"))

    def test_shortest_wait_property(self):
        result = search_queues(department="general outpatient")
        self.assertEqual(result.shortest_wait.clinic.name,
                         "Greenfield Health Centre (DEMO)")
        self.assertEqual(result.shortest_wait.wait_minutes, 30)


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Greenfield Health Centre (DEMO)", result.stdout)
        self.assertIn("MODERATE", result.stdout)
        self.assertIn("Your number: 13", result.stdout)
        self.assertIn("DEMO data", result.stdout)

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(data["demo"])
        self.assertEqual(data["department"], "general outpatient")
        self.assertEqual(data["total"], 9)
        self.assertTrue(all(r["demo"] for r in data["results"]))
        first = data["results"][0]
        self.assertEqual(first["clinic"],
                         "Greenfield Health Centre (DEMO)")
        self.assertEqual(first["wait_minutes"], 30)
        self.assertEqual(first["your_number"], 13)

    def test_cli_direct_flags_run(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--department", "dental"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Dental", result.stdout)
        self.assertIn("Lifeline Specialist Hospital (DEMO)", result.stdout)

    def test_cli_hospital_and_triage_flags_run(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--hospital", "unity", "--department", "emergency",
             "--triage", "urgent"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Unity Care Hospital (DEMO)", result.stdout)
        self.assertIn("Triage (Urgent)", result.stdout)

    def test_cli_invalid_department_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--department", "dialysis"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
