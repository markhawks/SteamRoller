#!/usr/bin/python3
"""Tests for explicit precheck report comparison."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.compare_reports import (
    ComparisonError,
    differences,
    load_precheck,
    normalized_summary,
    resolve_host_directory,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "scripts" / "compare_reports.py"


class CompareReportsTests(unittest.TestCase):
    def create_precheck(self, root, host, run_id, summary):
        run_directory = root / host / run_id
        run_directory.mkdir(parents=True)
        (run_directory / "precheck.txt").write_text("report\n", encoding="utf-8")
        (run_directory / "summary.json").write_text(
            json.dumps(summary), encoding="utf-8"
        )
        return run_directory

    def test_normalization_ignores_only_volatile_report_metadata(self):
        before = {
            "run_id": "20261218T090000Z",
            "timestamp_utc": "2026-12-18T09:00:00Z",
            "duration_seconds": 10,
            "suggested_reboot_command": "steamroller reboot TEST --host node",
            "repo_off": {
                "requested": False,
                "local_backup_directory": "/reports/old/repo-backup",
            },
            "checks": [{"name": "kernel", "status": "PASS", "duration": "1.0"}],
            "updates": {"total": 10},
        }
        after = {
            "run_id": "20261219T090000Z",
            "timestamp_utc": "2026-12-19T09:00:00Z",
            "duration_seconds": 30,
            "suggested_reboot_command": "steamroller reboot TEST --host node",
            "repo_off": {
                "requested": False,
                "local_backup_directory": "/reports/new/repo-backup",
            },
            "checks": [{"name": "kernel", "status": "PASS", "duration": "2.0"}],
            "updates": {"total": 3},
        }

        changes = differences(normalized_summary(before), normalized_summary(after))

        self.assertEqual(changes, [("updates.total", 10, 3)])

    def test_host_matching_is_case_insensitive(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "node-a.example.test").mkdir()
            resolved = resolve_host_directory(root, "NODE-A.EXAMPLE.TEST")
            self.assertEqual(resolved.name, "node-a.example.test")

    def test_non_precheck_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            run_directory = root / "node-a.example.test" / "20261218T090000Z"
            run_directory.mkdir(parents=True)
            (run_directory / "connectivity.txt").write_text("ok\n", encoding="utf-8")
            with self.assertRaises(ComparisonError):
                load_precheck(root / "node-a.example.test", "20261218T090000Z")

    def test_cli_requires_explicit_run_ids(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--report-root",
                    temporary_directory,
                    "--host",
                    "node-a.example.test",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("PRECHECK REPORT COMPARISON", result.stdout)
            self.assertIn("--from", result.stderr)
            self.assertIn("--to", result.stderr)

    def test_cli_prints_both_run_ids_and_operational_difference(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            from_run = "20261218T090000Z"
            to_run = "20261219T090000Z"
            self.create_precheck(
                root,
                "node-a.example.test",
                from_run,
                {"run_id": from_run, "status": "WARNING", "updates": {"total": 5}},
            )
            self.create_precheck(
                root,
                "node-a.example.test",
                to_run,
                {"run_id": to_run, "status": "PASS", "updates": {"total": 0}},
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--report-root",
                    str(root),
                    "--host",
                    "node-a.example.test",
                    "--from",
                    from_run,
                    "--to",
                    to_run,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("FROM RUN ID: " + from_run, result.stdout)
            self.assertIn("TO RUN ID:   " + to_run, result.stdout)
            self.assertIn("updates.total", result.stdout)


if __name__ == "__main__":
    unittest.main()
