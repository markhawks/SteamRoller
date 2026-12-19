#!/usr/bin/python3
"""Compare two explicitly selected SteamRoller precheck reports."""

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple


RUN_ID_PATTERN = re.compile(r"^[0-9]{8}T[0-9]{6}Z$")
IGNORED_TOP_LEVEL_KEYS = {
    "run_id",
    "timestamp_utc",
    "duration_seconds",
    "suggested_reboot_command",
}
IGNORED_REPO_OFF_KEYS = {"quarantine_directory", "local_backup_directory"}


class ComparisonError(Exception):
    """Raised when the requested comparison is not safe or possible."""


def resolve_host_directory(report_root: Path, host: str) -> Path:
    matches = [
        directory
        for directory in report_root.iterdir()
        if directory.is_dir() and directory.name.lower() == host.lower()
    ]
    exact_matches = [directory for directory in matches if directory.name == host]
    if len(exact_matches) == 1:
        return exact_matches[0]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise ComparisonError(f"no report directory found for host {host}")
    raise ComparisonError(
        f"multiple report directories match host {host}; use the exact directory name"
    )


def validate_run_id(run_id: str, option: str) -> None:
    if not RUN_ID_PATTERN.match(run_id):
        raise ComparisonError(
            f"{option} must be a UTC RUN ID in YYYYMMDDTHHMMSSZ format"
        )


def load_precheck(host_directory: Path, run_id: str) -> Dict[str, Any]:
    run_directory = host_directory / run_id
    if not run_directory.is_dir():
        raise ComparisonError(
            f"RUN ID {run_id} does not exist for host {host_directory.name}"
        )
    if not (run_directory / "precheck.txt").is_file():
        raise ComparisonError(f"RUN ID {run_id} is not a PRECHECK report")
    summary_path = run_directory / "summary.json"
    if not summary_path.is_file():
        raise ComparisonError(f"RUN ID {run_id} has no summary.json")
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ComparisonError(
            f"RUN ID {run_id} contains an unreadable summary.json: {error}"
        )
    if not isinstance(summary, dict):
        raise ComparisonError(f"RUN ID {run_id} summary.json is not a JSON object")
    recorded_run_id = str(summary.get("run_id", ""))
    if recorded_run_id and recorded_run_id != run_id:
        raise ComparisonError(
            f"RUN ID {run_id} does not match summary run_id {recorded_run_id}"
        )
    return summary


def normalized_summary(summary: Dict[str, Any]) -> Dict[str, Any]:
    normalized = {
        key: value
        for key, value in summary.items()
        if key not in IGNORED_TOP_LEVEL_KEYS
    }
    repo_off = normalized.get("repo_off")
    if isinstance(repo_off, dict):
        normalized["repo_off"] = {
            key: value
            for key, value in repo_off.items()
            if key not in IGNORED_REPO_OFF_KEYS
        }
    checks = normalized.get("checks")
    if isinstance(checks, list):
        normalized["checks"] = [
            {key: value for key, value in check.items() if key != "duration"}
            if isinstance(check, dict)
            else check
            for check in checks
        ]
    return normalized


def differences(before: Any, after: Any, path: str = "") -> List[Tuple[str, Any, Any]]:
    changes = []  # type: List[Tuple[str, Any, Any]]
    if isinstance(before, dict) and isinstance(after, dict):
        for key in sorted(set(before) | set(after)):
            child_path = f"{path}.{key}" if path else key
            if key not in before:
                changes.append((child_path, "<missing>", after[key]))
            elif key not in after:
                changes.append((child_path, before[key], "<missing>"))
            else:
                changes.extend(differences(before[key], after[key], child_path))
        return changes
    if before != after:
        changes.append((path or "value", before, after))
    return changes


def display_value(value: Any) -> str:
    if isinstance(value, str):
        return value or "<empty>"
    return json.dumps(value, sort_keys=True, ensure_ascii=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        usage="steamroller diff --host HOST --from RUN_ID --to RUN_ID"
    )
    parser.add_argument("--report-root", required=True, help=argparse.SUPPRESS)
    parser.add_argument("--host", required=True)
    parser.add_argument("--from", dest="from_run", required=True, metavar="RUN_ID")
    parser.add_argument("--to", dest="to_run", required=True, metavar="RUN_ID")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    report_root = Path(args.report_root)
    try:
        if not report_root.is_dir():
            raise ComparisonError(f"report root does not exist: {report_root}")
        validate_run_id(args.from_run, "--from")
        validate_run_id(args.to_run, "--to")
        if args.from_run == args.to_run:
            raise ComparisonError("--from and --to must identify different RUN IDs")
        host_directory = resolve_host_directory(report_root, args.host)
        before = load_precheck(host_directory, args.from_run)
        after = load_precheck(host_directory, args.to_run)
    except ComparisonError as error:
        parser.error(str(error))

    changes = differences(normalized_summary(before), normalized_summary(after))
    print("PRECHECK REPORT COMPARISON")
    print()
    print(f"Host: {host_directory.name}")
    print(f"FROM RUN ID: {args.from_run}")
    print(f"TO RUN ID:   {args.to_run}")
    print()
    if not changes:
        print("RESULT: NO OPERATIONAL DIFFERENCES")
        return 0
    print(f"RESULT: {len(changes)} OPERATIONAL DIFFERENCE(S)")
    print()
    for path, old_value, new_value in changes:
        print(path)
        print(f"  FROM: {display_value(old_value)}")
        print(f"  TO:   {display_value(new_value)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
