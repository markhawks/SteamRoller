#!/usr/bin/python3
"""Tests for host-filtered report listing."""

import tempfile
import unittest
from pathlib import Path

from scripts.list_reports import collect_rows


class ListReportsTests(unittest.TestCase):
    def test_collect_rows_filters_host_case_insensitively(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            report_root = Path(temporary_directory)
            selected = report_root / "db-a01.ops.example" / "20261219T090000Z"
            other = report_root / "app-a01.ops.example" / "20261219T100000Z"
            selected.mkdir(parents=True)
            other.mkdir(parents=True)
            (selected / "precheck.txt").write_text("report\n", encoding="utf-8")
            (other / "reboot.txt").write_text("report\n", encoding="utf-8")

            rows = collect_rows(report_root, "DB-A01.OPS.EXAMPLE")

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], "db-a01.ops.example")
            self.assertEqual(rows[0][2], "20261219T090000Z")
            self.assertEqual(rows[0][3], "PRECHECK")

    def test_collect_rows_without_host_keeps_all_reports(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            report_root = Path(temporary_directory)
            first = report_root / "db-a01.ops.example" / "20261219T090000Z"
            second = report_root / "app-a01.ops.example" / "20261219T100000Z"
            first.mkdir(parents=True)
            second.mkdir(parents=True)

            self.assertEqual(len(collect_rows(report_root)), 2)


if __name__ == "__main__":
    unittest.main()
