"""Tests of the release pause: a repository is skipped while a release pull request is open, or from the cut-off of
its open release milestone until the release's tag."""

import datetime
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

import release_pause  # noqa: E402

TODAY = datetime.date(2026, 12, 16)


def pull(number, head_ref):
    return {"number": number, "head": {"ref": head_ref}, "base": {"ref": "develop"}}


def milestone(title, description):
    return {"title": title, "description": description}


def no_tags(title):
    return False


class ReleasePullRequestTest(unittest.TestCase):
    def test_a_repository_with_an_open_release_pull_request_is_paused(self):
        decision = release_pause.decide(
            [pull(7, "feature/x"), pull(9, "release/8.19")], [], no_tags, TODAY
        )
        self.assertTrue(decision.paused)
        self.assertIn("#9", decision.reason)
        self.assertIn("release/8.19", decision.reason)

    def test_a_repository_without_a_release_pull_request_is_not_paused(self):
        decision = release_pause.decide(
            [pull(7, "feature/x"), pull(8, "fix/release-notes"), pull(10, "hotfix/8.5.1")],
            [],
            no_tags,
            TODAY,
        )
        self.assertFalse(decision.paused)
        self.assertEqual("", decision.reason)

    def test_a_repository_without_any_pull_request_is_not_paused(self):
        self.assertFalse(release_pause.decide([], [], no_tags, TODAY).paused)


class CutOffTest(unittest.TestCase):
    def test_a_reached_cut_off_without_a_tag_pauses(self):
        decision = release_pause.decide(
            [], [milestone("8.19", "Cut-off 2026-12-10, cut 2026-12-12.")], no_tags, TODAY
        )
        self.assertTrue(decision.paused)
        self.assertIn("8.19", decision.reason)
        self.assertIn("2026-12-10", decision.reason)

    def test_the_day_of_the_cut_off_pauses(self):
        decision = release_pause.decide(
            [], [milestone("8.19", "Cut-off 2026-12-16")], no_tags, TODAY
        )
        self.assertTrue(decision.paused)

    def test_a_cut_off_in_the_future_does_not_pause(self):
        decision = release_pause.decide(
            [], [milestone("8.19", "Cut-off 2026-12-17")], no_tags, TODAY
        )
        self.assertFalse(decision.paused)

    def test_the_tag_of_the_release_ends_the_pause(self):
        decision = release_pause.decide(
            [],
            [milestone("8.16", "Cut-off 2026-11-24, cut 2026-11-26")],
            lambda title: title == "8.16",
            TODAY,
        )
        self.assertFalse(decision.paused)

    def test_a_milestone_without_a_cut_off_does_not_pause(self):
        for description in (None, "", "The release after 8.17.", "Cut-off to be decided"):
            with self.subTest(description=description):
                decision = release_pause.decide([], [milestone("8.19", description)], no_tags, TODAY)
                self.assertFalse(decision.paused)

    def test_the_cut_off_is_read_in_any_letter_case(self):
        decision = release_pause.decide(
            [], [milestone("8.19", "cut-off 2026-12-01")], no_tags, TODAY
        )
        self.assertTrue(decision.paused)

    def test_one_reached_cut_off_among_several_milestones_pauses(self):
        decision = release_pause.decide(
            [],
            [
                milestone("9.0", "The vault content format of 9.0."),
                milestone("8.19", "Cut-off 2027-01-10"),
                milestone("8.18", "Cut-off 2026-12-14"),
            ],
            no_tags,
            TODAY,
        )
        self.assertTrue(decision.paused)
        self.assertIn("8.18", decision.reason)


class SelectionTest(unittest.TestCase):
    def test_only_the_paused_repositories_are_dropped(self):
        decisions = {
            "a/one": release_pause.Decision(True, "release pull request #1 (release/1.0)"),
            "a/two": release_pause.Decision(False, ""),
        }
        kept, skipped = release_pause.select(["a/one", "a/two"], decisions)
        self.assertEqual(["a/two"], kept)
        self.assertEqual({"a/one": "release pull request #1 (release/1.0)"}, skipped)


if __name__ == "__main__":
    unittest.main()
