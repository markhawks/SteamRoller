#!/usr/bin/python3
"""Render one SteamRoller run as an operator-oriented fleet summary."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Dict, List


class Palette:
    def __init__(self) -> None:
        enabled = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None
        self.red = "\033[1;31m" if enabled else ""
        self.yellow = "\033[1;33m" if enabled else ""
        self.green = "\033[1;32m" if enabled else ""
        self.bold = "\033[1m" if enabled else ""
        self.reset = "\033[0m" if enabled else ""

    def status(self, value: str) -> str:
        if value == "PASS":
            color = self.green
        elif value in {"WARNING", "SUCCESS WITH WARNINGS"}:
            color = self.yellow
        else:
            color = self.red
        return f"{color}{value}{self.reset}"


def expected_hosts(inventory: str) -> List[str]:
    try:
        result = subprocess.run(
            ["ansible-inventory", "-i", inventory, "--list"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        data = json.loads(result.stdout)
        return sorted(data.get("_meta", {}).get("hostvars", {}).keys())
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError):
        return []


def read_connectivity(path: Path) -> Dict[str, object]:
    values = {}  # type: Dict[str, str]
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return {
        "host": values.get("HOST", path.parent.parent.name),
        "fqdn": values.get("SERVER_NAME", path.parent.parent.name),
        "status": values.get("RESULT", "FAIL"),
        "os": {},
        "kernel": {},
        "updates": {},
        "warnings": [],
        "failures": [] if values.get("RESULT") == "PASS" else ["Connectivity validation failed"],
        "duration_seconds": "-",
        "report_dir": str(path.parent),
    }


def load_rows(report_root: Path, run_id: str) -> List[Dict[str, object]]:
    rows = []  # type: List[Dict[str, object]]
    for path in sorted(report_root.glob(f"*/{run_id}/summary.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            row["report_dir"] = str(path.parent)
            rows.append(row)
        except (OSError, json.JSONDecodeError) as error:
            rows.append(
                {
                    "host": path.parent.parent.name,
                    "fqdn": path.parent.parent.name,
                    "status": "FAIL",
                    "failures": [f"Invalid summary.json: {error}"],
                    "warnings": [],
                    "report_dir": str(path.parent),
                }
            )
    if not rows:
        for path in sorted(report_root.glob(f"*/{run_id}/connectivity.txt")):
            rows.append(read_connectivity(path))
    return rows


def text(value: object, maximum: int) -> str:
    rendered = str(value if value not in (None, "") else "-")
    return rendered if len(rendered) <= maximum else rendered[: maximum - 1] + "…"


def service_name(line: object) -> str:
    """Extract a systemd unit name from systemctl --failed output."""
    fields = str(line).strip().lstrip("●").strip().split()
    return fields[0] if fields else "unknown-service"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report-root", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--expected-host", action="append")
    args = parser.parse_args()

    palette = Palette()
    report_root = Path(args.report_root)
    rows = load_rows(report_root, args.run_id)
    present_hosts = {str(row.get("host", "")) for row in rows}
    expected = args.expected_host or expected_hosts(args.inventory)
    for host in expected:
        if host not in present_hosts:
            rows.append(
                {
                    "host": host,
                    "fqdn": host,
                    "status": "FAIL",
                    "failures": ["No report produced; inspect the Ansible execution error"],
                    "warnings": [],
                    "report_dir": "-",
                }
            )
    rows.sort(key=lambda row: str(row.get("host", "")))

    print()
    print(f"{palette.bold}STEAMROLLER RUN SUMMARY{palette.reset}")
    print(f"Run: {args.run_id}    Environment: {args.environment}    Hosts: {len(rows)}")
    print()
    headers = ("SERVER", "RESULT", "RHEL", "RUNNING KERNEL", "NEXT KERNEL", "UPDATES", "WARN", "FAIL", "SECONDS")
    widths = (20, 10, 8, 30, 30, 9, 6, 6, 8)
    print(" ".join(f"{header:<{width}}" for header, width in zip(headers, widths)))
    print(" ".join("-" * width for width in widths))

    failed = 0
    warned = 0
    for row in rows:
        status = str(row.get("status", "FAIL"))
        failures = list(row.get("failures", []) or [])
        warnings = list(row.get("warnings", []) or [])
        os_data = row.get("os", {}) or {}
        kernel_data = row.get("kernel", {}) or {}
        updates = row.get("updates", {}) or {}
        if status == "FAIL" or failures:
            failed += 1
        elif status == "WARNING" or warnings:
            warned += 1
        values = (
            text(row.get("fqdn") or row.get("host"), widths[0]),
            palette.status(status),
            text(os_data.get("version", "-"), widths[2]),
            text(kernel_data.get("running", "-"), widths[3]),
            text(kernel_data.get("planned", "-"), widths[4]),
            text(updates.get("total", "-"), widths[5]),
            str(len(warnings)),
            str(len(failures)),
            text(row.get("duration_seconds", "-"), widths[8]),
        )
        # Status contains optional terminal color sequences, so pad its raw value first.
        display = [f"{values[0]:<{widths[0]}}", f"{palette.status(status):<{widths[1] + len(palette.status(status)) - len(status)}}"]
        display.extend(f"{value:<{width}}" for value, width in zip(values[2:], widths[2:]))
        print(" ".join(display))

    for row in rows:
        failures = list(row.get("failures", []) or [])
        warnings = list(row.get("warnings", []) or [])
        if not failures and not warnings:
            continue
        server = row.get("fqdn") or row.get("host")
        print()
        print(f"{palette.bold}{server}{palette.reset}")
        for finding in failures:
            print(f"  {palette.red}[FAIL]{palette.reset} {finding}")
        for finding in warnings:
            print(f"  {palette.yellow}[WARNING]{palette.reset} {finding}")

    quarantine_rows = [
        row for row in rows if row.get("operation") == "repo_quarantine"
    ]
    if quarantine_rows:
        print()
        print(f"{palette.bold}REPOSITORY QUARANTINE DETAILS{palette.reset}")
        for row in quarantine_rows:
            server = row.get("fqdn") or row.get("host")
            files = list(row.get("quarantined_files", []) or [])
            allowed_files = list(
                row.get("allowed_repository_files", ["redhat.repo"]) or []
            )
            local_backup = row.get("local_backup_directory")
            if not local_backup and row.get("report_dir") not in (None, "", "-"):
                local_backup = str(Path(str(row["report_dir"])) / "repo-backup")
            print()
            print(f"{palette.bold}{server}{palette.reset} [{palette.status(str(row.get('status', 'FAIL')))}]")
            print(f"  Scanned directory: {row.get('source_directory', '/etc/yum.repos.d')}")
            print(f"  Allowed files left in place: {', '.join(allowed_files) or 'none'}")
            print(f"  Custom .repo files found: {len(files)}")
            print(f"  Local backup: {local_backup or '-'}")
            print(f"  Remote quarantine: {row.get('quarantine_directory') or '-'}")
            if files:
                print("  Files backed up and moved:")
                for filename in files:
                    print(f"    [{palette.status('PASS')}] {filename}")
            else:
                print("  Files backed up and moved: none (no action required)")
            print(f"  Report: {row.get('report_dir', '-')}")

    precheck_repo_off_rows = [
        row for row in rows if (row.get("repo_off", {}) or {}).get("requested")
    ]
    if precheck_repo_off_rows:
        print()
        print(f"{palette.bold}PRECHECK REPOSITORY QUARANTINE{palette.reset}")
        for row in precheck_repo_off_rows:
            server = row.get("fqdn") or row.get("host")
            repo_off = row.get("repo_off", {}) or {}
            files = list(repo_off.get("quarantined_files", []) or [])
            print()
            print(f"{palette.bold}{server}{palette.reset}")
            print("  Requested with --repo-off: yes")
            print(f"  Scanned directory: {repo_off.get('source_directory', '/etc/yum.repos.d')}")
            print(f"  Local backup: {repo_off.get('local_backup_directory') or '-'}")
            print(f"  Remote quarantine: {repo_off.get('quarantine_directory') or '-'}")
            if files:
                print("  Files backed up and moved before precheck:")
                for filename in files:
                    print(f"    [{palette.status('PASS')}] {filename}")
            else:
                print("  Files backed up and moved before precheck: none (no action required)")

    reboot_rows = [row for row in rows if row.get("operation") == "reboot"]
    if reboot_rows:
        print()
        print(f"{palette.bold}REBOOT DETAILS{palette.reset}")
        for row in reboot_rows:
            server = row.get("fqdn") or row.get("host")
            status = str(row.get("status", "FAIL"))
            reboot = row.get("reboot", {}) or {}
            boot_changed = bool(reboot.get("boot_id_changed", False))
            missing_mounts = list(reboot.get("missing_mounts_after", []) or [])
            new_failed = list(reboot.get("new_failed_services", []) or [])
            print()
            print(f"{palette.bold}{server}{palette.reset} [{palette.status(status)}]")
            print(f"  Previous uptime: {reboot.get('previous_uptime_days', '-')} days")
            print(f"  Current uptime: {reboot.get('current_uptime_seconds', '-')} seconds")
            print(f"  Previous kernel: {reboot.get('previous_kernel') or '-'}")
            print(f"  Current kernel: {reboot.get('current_kernel') or '-'}")
            print(f"  Newest installed kernel: {reboot.get('newest_installed_kernel') or '-'}")
            print(
                f"  Boot ID changed: "
                f"{palette.status('PASS' if boot_changed else 'FAIL')}"
            )
            print(
                f"  Mandatory mounts: "
                f"{palette.status('PASS' if not missing_mounts else 'FAIL')}"
            )
            if missing_mounts:
                print(f"  Missing mounts: {', '.join(missing_mounts)}")
            print("  New failed services:")
            if new_failed:
                for service in new_failed:
                    print(f"    [{palette.status('FAIL')}] {service_name(service)}")
            else:
                print(f"    [{palette.status('PASS')}] none")
            print(f"  Reboot duration: {row.get('duration_seconds', '-')} seconds")
            print(f"  Report: {row.get('report_dir', '-')}")

    update_rows = [row for row in rows if row.get("operation") == "dnf_update"]
    if update_rows:
        print()
        print(f"{palette.bold}DNF UPDATE DETAILS{palette.reset}")
        for row in update_rows:
            server = row.get("fqdn") or row.get("host")
            status = str(row.get("status", "FAIL"))
            update = row.get("dnf_update", {}) or {}
            postgresql_unit = update.get("postgresql_unit", {}) or {}
            kernel = row.get("kernel", {}) or {}
            updates = row.get("updates", {}) or {}
            new_failed = list(update.get("new_failed_units", []) or [])
            cancelled = bool(update.get("cancelled", False))
            authorization = str(update.get("authorization", "NORMAL"))
            overridden = list(update.get("overridden_precheck_failures", []) or [])
            accepted_dnf = list(update.get("accepted_dnf_check_failures", []) or [])
            new_dnf = list(update.get("new_dnf_check_findings_after", []) or [])
            simulation = update.get("assumeno_simulation", {}) or {}
            print()
            print(f"{palette.bold}{server}{palette.reset} [{palette.status(status)}]")
            print(f"  Packages available before: {updates.get('before', '-')}")
            print(f"  Packages remaining: {updates.get('remaining', '-')}")
            print(f"  Transaction exit code: {update.get('transaction_exit_code', '-')}")
            print(f"  Cancelled by operator: {'yes' if cancelled else 'no'}")
            print(f"  Update authorization: {authorization}")
            if overridden:
                print("  Overridden precheck failures:")
                for finding in overridden:
                    print(f"    [{palette.status('WARNING')}] {finding}")
            if simulation.get("requested"):
                print("  DNF update --assumeno:")
                print(f"    Exit code: {simulation.get('exit_code', '-')}")
                print(
                    "    Dependency resolution: "
                    f"{palette.status('PASS' if simulation.get('successful') else 'FAIL')}"
                )
                print(f"    Evidence: {simulation.get('report') or '-'}")
            if accepted_dnf:
                print("  Accepted pre-existing DNF check findings:")
                for finding in accepted_dnf:
                    print(f"    [{palette.status('WARNING')}] {finding}")
            print(f"  Previous running kernel: {kernel.get('previous') or '-'}")
            print(f"  Current running kernel: {kernel.get('running') or '-'}")
            print(f"  Newest installed kernel: {kernel.get('newest_installed') or '-'}")
            dnf_check_status = (
                "PASS" if update.get("dnf_check_exit_code") == 0 else
                "WARNING" if accepted_dnf and not new_dnf else
                "FAIL"
            )
            print(f"  DNF package check: {palette.status(dnf_check_status)}")
            if new_dnf:
                print("  New post-update DNF findings:")
                for finding in new_dnf:
                    print(f"    [{palette.status('FAIL')}] {finding}")
            print(f"  Reboot required: {'yes' if update.get('reboot_required') else 'no'}")
            print("  New failed services:")
            if new_failed:
                for service in new_failed:
                    print(f"    [{palette.status('FAIL')}] {service_name(service)}")
            else:
                print(f"    [{palette.status('PASS')}] none")
            print(f"  Transaction log: {update.get('transaction_log') or '-'}")
            if postgresql_unit.get("mode") != "disabled":
                print("  PostgreSQL unit protection:")
                print(f"    Mode: {postgresql_unit.get('mode') or '-'}")
                print(
                    "    Customized before update: "
                    f"{'yes' if postgresql_unit.get('customized_before') else 'no'}"
                )
                print(f"    RPM owner: {postgresql_unit.get('rpm_owner') or '-'}")
                print(f"    Remote backup: {postgresql_unit.get('remote_backup') or '-'}")
                print(f"    Difference report: {postgresql_unit.get('diff') or '-'}")
                if postgresql_unit.get("mode") == "restore":
                    print(
                        "    Restored: "
                        f"{'yes' if postgresql_unit.get('restored') else 'no/not needed'}"
                    )
                    print(
                        "    Restore validation: "
                        f"{postgresql_unit.get('restore_validation') or '-'}"
                    )
            print(
                "  Suggested reboot command: "
                f"{update.get('suggested_reboot_command') or '-'}"
            )
            print(f"  Duration: {row.get('duration_seconds', '-')} seconds")
            print(f"  Report: {row.get('report_dir', '-')}")

    detailed_rows = [
        row for row in rows
        if row.get("operation") != "dnf_update"
        and (row.get("os") or row.get("disk_space"))
    ]
    if detailed_rows:
        print()
        print(f"{palette.bold}HOST DETAILS{palette.reset}")
        for row in detailed_rows:
            server = row.get("fqdn") or row.get("host")
            status = str(row.get("status", "FAIL"))
            os_data = row.get("os", {}) or {}
            package_manager = row.get("package_manager", {}) or {}
            kernel = row.get("kernel", {}) or {}
            updates = row.get("updates", {}) or {}
            disk_space = row.get("disk_space", {}) or {}
            filesystems = row.get("filesystems", []) or []
            inode_thresholds = row.get("inode_thresholds", {}) or {}
            fstab_mounts = row.get("fstab_mounts", {}) or {}
            failed_services = row.get("failed_services", []) or []
            print()
            print(f"{palette.bold}{server}{palette.reset} [{palette.status(status)}]")
            print(f"  OS: RHEL {os_data.get('version', '-')}")
            if package_manager:
                manager_name = str(package_manager.get("name", "-")).upper()
                update_supported_value = package_manager.get("update_supported", True)
                update_supported = (
                    update_supported_value
                    if isinstance(update_supported_value, bool)
                    else str(update_supported_value).lower() in {"true", "yes", "1"}
                )
                print(f"  Package manager: {manager_name}")
                print(
                    "  SteamRoller update: "
                    f"{'supported' if update_supported else 'NOT SUPPORTED (assessment-only)'}"
                )
                simulation = package_manager.get("read_only_simulation", {}) or {}
                if simulation.get("command"):
                    print(
                        f"  {simulation.get('command')}: "
                        f"exit {simulation.get('exit_code', '-')}; "
                        f"resolution "
                        f"{palette.status('PASS' if simulation.get('successful') else 'FAIL')}"
                    )
            print(f"  Running kernel: {kernel.get('running', '-')}")
            print(f"  Newest installed kernel: {kernel.get('newest_installed') or '-'}")
            print(f"  Next kernel: {kernel.get('planned') or '-'}")
            print(
                f"  Uptime: {row.get('uptime_days', '-')} days "
                f"[{row.get('uptime_severity', '-')}]"
            )
            if row.get("suggested_reboot_command"):
                print(
                    "  Suggested reboot command: "
                    f"{row.get('suggested_reboot_command')}"
                )
            print(
                "  Updates: "
                f"{updates.get('total', '-')} total, "
                f"{updates.get('kernel', '-')} kernel, "
                f"{updates.get('systemd', '-')} systemd, "
                f"{updates.get('glibc', '-')} glibc"
            )
            for label in ("root", "boot"):
                disk = disk_space.get(label, {}) or {}
                if not disk:
                    continue
                print(
                    f"  Disk {disk.get('path', label)}: "
                    f"{disk.get('free_mb', '-')} MiB free / {disk.get('total_mb', '-')} MiB total; "
                    f"minimum {disk.get('minimum_free_mb', '-')} MiB "
                    f"[{palette.status(str(disk.get('status', 'FAIL')))}]"
                )
            for mount_path in ("/", "/boot"):
                filesystem = next(
                    (item for item in filesystems if item.get("mount") == mount_path), None
                )
                if not filesystem or not filesystem.get("inode_total"):
                    continue
                inode_percent = (
                    int(filesystem.get("inode_used", 0)) * 100 /
                    int(filesystem["inode_total"])
                )
                inode_status = (
                    "FAIL" if inode_percent >= int(inode_thresholds.get("failure_percent", 95))
                    else "WARNING" if inode_percent >= int(inode_thresholds.get("warning_percent", 80))
                    else "PASS"
                )
                print(
                    f"  Inodes {mount_path}: {inode_percent:.1f}% used "
                    f"[{palette.status(inode_status)}]"
                )
            if fstab_mounts:
                print(
                    "  Mandatory fstab mounts: "
                    f"{', '.join(fstab_mounts.get('required', [])) or 'none'}; "
                    f"missing {', '.join(fstab_mounts.get('missing', [])) or 'none'}; "
                    f"read-only {', '.join(fstab_mounts.get('read_only', [])) or 'none'}"
                )
            if failed_services:
                print(
                    "  Failed services: "
                    + ", ".join(service_name(line) for line in failed_services)
                    + f" [{palette.status('WARNING')}]"
                )
            else:
                print(f"  Failed services: none [{palette.status('PASS')}]")
            print(f"  Report: {row.get('report_dir', '-')}")

    satellite_rows = [
        row for row in rows if row.get("registration_mode") == "satellite"
    ]
    if satellite_rows:
        print()
        print(f"{palette.bold}SATELLITE DETAILS{palette.reset}")
        for row in satellite_rows:
            server = row.get("fqdn") or row.get("host")
            satellite = row.get("satellite", {}) or {}
            registration_status = str(satellite.get("registration_status", "unknown"))
            registration_result = "PASS" if registration_status == "Registered" else "FAIL"
            overall_status = str(satellite.get("subscription_overall_status", "unknown"))
            content_access_mode = str(satellite.get("content_access_mode", "unknown"))
            repositories = satellite.get("enabled_repositories", []) or []
            repositories_enabled = bool(satellite.get("all_repositories_enabled", False))
            consumer_matches = bool(satellite.get("consumer_name_matches", False))
            consumer_result = "PASS" if consumer_matches else "FAIL"
            validation_mode = satellite.get("consumer_validation_mode", "unknown")
            print()
            print(f"{palette.bold}{server}{palette.reset}")
            print(
                f"  Mode: {row.get('registration_mode', 'satellite')} "
                f"(policy: {row.get('registration_mode_policy', 'auto')})"
            )
            print(f"  Satellite server: {satellite.get('server') or '-'}")
            print(
                f"  Consumer name found: {satellite.get('consumer_name') or '-'} "
                f"[{palette.status(consumer_result)}]"
            )
            print(f"  Expected consumer name: {satellite.get('expected_consumer_name') or '-'}")
            print(f"  Consumer validation: {validation_mode}")
            print(f"  Organization: {satellite.get('organization') or '-'}")
            print(f"  Environment name: {satellite.get('environment_name') or '-'}")
            print(f"  Lifecycle environment: {satellite.get('lifecycle_environment') or '-'}")
            print(f"  Content view: {satellite.get('content_view') or '-'}")
            print(
                f"  Registration status: {registration_status} "
                f"[{palette.status(registration_result)}]"
            )
            if overall_status == "Disabled" and content_access_mode == "Simple Content Access":
                overall_display = "Disabled (expected with Simple Content Access)"
                overall_result = "PASS"
            else:
                overall_display = overall_status
                overall_result = "PASS" if registration_result == "PASS" else "FAIL"
            print(
                f"  Subscription overall status: {overall_display} "
                f"[{palette.status(overall_result)}]"
            )
            print(f"  Content access mode: {content_access_mode}")
            print("  Enabled repositories:")
            if repositories:
                repository_result = "PASS" if repositories_enabled else "FAIL"
                for repository in repositories:
                    print(
                        f"    [{palette.status(repository_result)}] "
                        f"{repository} (Enabled=1)"
                    )
            else:
                print(f"    [{palette.status('FAIL')}] none")

    postgresql_rows = [row for row in rows if "postgresql" in row]
    if postgresql_rows:
        print()
        print(f"{palette.bold}POSTGRESQL DETAILS{palette.reset}")
        for row in postgresql_rows:
            server = row.get("fqdn") or row.get("host")
            postgresql = row.get("postgresql", {}) or {}
            installed = bool(postgresql.get("installed", False))
            source = str(postgresql.get("source", "UNKNOWN"))
            data_directory = str(postgresql.get("data_directory", "NOT DETECTED"))
            packages = list(postgresql.get("installed_packages", []) or [])
            updates = list(postgresql.get("available_updates", []) or [])
            source_result = "WARNING" if source in {"MIXED", "UNKNOWN"} else "PASS"
            print()
            print(f"{palette.bold}{server}{palette.reset}")
            print(f"  PostgreSQL installed: {'yes' if installed else 'no'}")
            print(f"  Package source: {source} [{palette.status(source_result)}]")
            if not installed:
                data_directory_result = "PASS"
            elif data_directory == "/var/lib/pgsql/data":
                data_directory_result = "PASS"
            else:
                data_directory_result = "WARNING"
            print(
                f"  Configured data directory: {data_directory} "
                f"[{palette.status(data_directory_result)}]"
            )
            print("  Installed packages:")
            installed_versions = {}  # type: Dict[str, str]
            if packages:
                for record in packages:
                    fields = str(record).split("|", 3)
                    name = fields[0] if fields else str(record)
                    version = fields[1] if len(fields) > 1 else "-"
                    vendor = fields[2] if len(fields) > 2 else "unknown"
                    installed_versions[name] = version
                    print(f"    {name}: {version} (vendor: {vendor})")
            else:
                print("    none")
            print("  Available PostgreSQL updates:")
            if updates:
                for update in updates:
                    fields = str(update).split()
                    package_arch = fields[0] if fields else str(update)
                    name = package_arch.rsplit(".", 1)[0]
                    next_version = fields[1] if len(fields) > 1 else "unknown"
                    repository = fields[2] if len(fields) > 2 else "unknown"
                    current_version = installed_versions.get(name, "not installed")
                    print(
                        f"    [UPDATE] {name}: {current_version} -> {next_version} "
                        f"(repo: {repository})"
                    )
            else:
                print(f"    [{palette.status('PASS')}] none")

    print()
    passed = len(rows) - failed - warned
    print(
        f"Fleet result: {palette.green}{passed} PASS{palette.reset}, "
        f"{palette.yellow}{warned} WARNING{palette.reset}, "
        f"{palette.red}{failed} FAIL{palette.reset}"
    )
    print(f"Reports: {report_root}/*/{args.run_id}/")
    if not rows:
        print(f"{palette.red}[FAIL] No host reports were produced.{palette.reset}")
        return 2
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
