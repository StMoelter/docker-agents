from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import subprocess

from updates import refresh


class RefreshTest(TestCase):
    def setUp(self):
        self.calls = []
        self.current = ("1.0.0", "2.0.0")
        self.wanted = ("1.1.0", "2.0.0")

    def run_update(self, wanted, candidate=None, fail_smoke=False):
        def invoke(*args):
            self.calls.append(args)
            if args[:2] == ("image", "inspect"):
                return "old"
            if args[0] == "build":
                return "new"
            return ""

        def smoke(*args):
            if fail_smoke:
                raise subprocess.CalledProcessError(1, "smoke")

        with mock.patch.object(refresh, "docker", side_effect=invoke), \
             mock.patch.object(refresh, "versions", side_effect=[self.current, candidate or wanted]), \
             mock.patch.object(refresh, "check_space"), \
             mock.patch.object(refresh, "smoke", side_effect=smoke):
            refresh.update(wanted)

    def test_same_versions_leave_active_tag_alone(self):
        self.run_update(self.current)
        self.assertFalse(any(c[0] in ("build", "tag") for c in self.calls))

    def test_checked_candidate_replaces_active_and_retains_previous(self):
        self.run_update(self.wanted)
        self.assertEqual([c for c in self.calls if c[0] == "tag"],
                         [("tag", "old", "docker-agents:previous"), ("tag", "new", "docker-agents:local")])

    def test_wrong_version_or_failed_smoke_never_changes_tags(self):
        for candidate, fail in [(self.current, False), (self.wanted, True)]:
            with self.subTest(candidate=candidate):
                with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                    self.run_update(self.wanted, candidate, fail)
                self.assertFalse(any(c[0] == "tag" for c in self.calls))

    def test_failed_candidate_still_gets_cleaned_up_and_error_is_reported(self):
        with TemporaryDirectory() as directory, mock.patch.object(refresh, "ROOT", Path(directory)), \
             mock.patch.object(refresh, "latest", return_value="1.0.0"), \
             mock.patch.object(refresh, "update", side_effect=ValueError("CLI-Test fehlgeschlagen")), \
             mock.patch.object(refresh, "cleanup") as cleanup:
            self.assertEqual(refresh.main(), 1)
            cleanup.assert_called_once()
            self.assertIn("CLI-Test fehlgeschlagen", (Path(directory) / "update-status.txt").read_text())

    def test_low_docker_space_skips_build_with_actionable_status(self):
        with mock.patch.object(refresh, "docker", return_value="1200 1600"):
            with self.assertRaisesRegex(ValueError, "Docker-Speicher"):
                refresh.check_space("old")
