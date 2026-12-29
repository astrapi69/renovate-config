"""Tests of the preset's schedule: a scheduled run falls into the window in which the preset lets Renovate propose
updates, also when GitHub starts it hours late. Outside the window Renovate ends green and proposes nothing."""

import datetime
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONDAY = datetime.datetime(2026, 12, 21)


def workflow_cron():
    workflow = (ROOT / ".github/workflows/renovate.yml").read_text(encoding="utf-8")
    crons = re.findall(r"- cron: '([^']+)'", workflow)
    if len(crons) != 1:
        raise AssertionError(f"one cron line expected in renovate.yml, found {crons}")
    return crons[0]


def preset_schedules():
    return json.loads((ROOT / "default.json").read_text(encoding="utf-8"))["schedule"]


def field_holds(field, value):
    """Whether a cron field of the forms used here (`*`, a number, a range) holds the value."""
    if field == "*":
        return True
    first, _, last = field.partition("-")
    return int(first) <= value <= int(last or first)


def in_the_window(moment):
    values = (moment.minute, moment.hour, moment.day, moment.month, moment.isoweekday() % 7)
    return any(
        all(field_holds(field, value) for field, value in zip(schedule.split(), values, strict=True))
        for schedule in preset_schedules()
    )


def planned_start():
    minute, hour, *days = workflow_cron().split()
    if days != ["*", "*", "1"]:
        raise AssertionError(f"the run is planned for Mondays, but its days are {days}")
    return MONDAY.replace(hour=int(hour), minute=int(minute))


class ScheduleWindowTest(unittest.TestCase):
    def test_the_planned_start_is_in_the_window(self):
        self.assertTrue(in_the_window(planned_start()))

    def test_a_run_that_github_starts_late_is_in_the_window(self):
        for case, moment in {
            "started at 10:45 (run 50783334523)": datetime.datetime(2026, 12, 21, 10, 45),
            "started at 11:43 (run 52287857410)": datetime.datetime(2026, 12, 28, 11, 43),
            "twelve hours late": planned_start() + datetime.timedelta(hours=12),
        }.items():
            with self.subTest(case):
                self.assertTrue(in_the_window(moment), f"{moment} is outside {preset_schedules()}")

    def test_updates_are_proposed_once_a_week(self):
        days = {(MONDAY + datetime.timedelta(days=day)).strftime("%A") for day in range(7)
                if in_the_window(planned_start() + datetime.timedelta(days=day))}
        self.assertEqual({"Monday"}, days)


if __name__ == "__main__":
    unittest.main()
