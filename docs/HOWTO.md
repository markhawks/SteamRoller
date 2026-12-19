# SteamRoller 0.3.5 Operator HOWTO

[Versione italiana](HOWTO.it.md)

This document describes every SteamRoller command available in version 0.3.5.
Examples assume a source checkout in `/root/SteamRoller` and root execution.

## Topics and command index

1. [Source installation and Bash completion](#1-install-the-source-command-and-completion) — `install-source-path.sh`, `steamroller`, `strl`
2. [Bash completion](#2-bash-completion) — `Tab` suggestions
3. [SSH key profiles](#3-ssh-key-profiles) — `-sk`, `--ssh-key`
4. [Version](#4-version) — `steamroller version`
5. [Inventory management](#5-inventory-management) — `inventory create`, `add`, `del`, `list`
6. [Doctor](#6-doctor) — `steamroller doctor`
7. [Effective configuration](#7-effective-configuration) — `steamroller config`
8. [Connectivity](#8-connectivity) — `steamroller connectivity`
9. [Precheck](#9-precheck) — `steamroller precheck`
10. [Precheck with repository quarantine](#10-precheck-with-repository-quarantine) — `precheck --repo-off`
11. [Standalone repository quarantine](#11-standalone-repository-quarantine) — `steamroller repo-off`
12. [Controlled sequential reboot](#12-controlled-sequential-reboot) — `steamroller reboot`
13. [Interactive DNF update](#13-interactive-single-host-dnf-update) — `steamroller update`
14. [Report status and comparison](#14-report-status) — `steamroller status`, `steamroller diff`
15. [Satellite environment expectations](#15-satellite-environment-expectations) — environment configuration
16. [Standalone Satellite diagnostic](#16-standalone-satellite-diagnostic) — `test_satellite_check.sh`
17. [Exit behavior](#17-exit-behavior) — results and error handling

### Complete command synopsis

`strl` accepts the same syntax as `steamroller`:

```text
steamroller version
steamroller doctor ENVIRONMENT
steamroller config [ENVIRONMENT]
steamroller inventory {create|add|del|list} [options]
steamroller connectivity ENVIRONMENT [--host HOST ...] [-q|--quiet] [-sk|--ssh-key KEY_OR_PROFILE]
steamroller precheck ENVIRONMENT [--host HOST ...] [-q|--quiet] [--repo-off] [-sk|--ssh-key KEY_OR_PROFILE]
steamroller repo-off ENVIRONMENT [--host HOST ...] [-q|--quiet] [-sk|--ssh-key KEY_OR_PROFILE]
steamroller reboot ENVIRONMENT --host HOST [--host HOST ...] [-q|--quiet] [-sk|--ssh-key KEY_OR_PROFILE] [--confirm] [--timeout SECONDS]
steamroller update ENVIRONMENT --host HOST [-sk|--ssh-key KEY_OR_PROFILE] [-F|--force] [--allow-dnf-check-failure] [--preserve-postgresql-unit {backup|restore}]
steamroller status [--host HOST]
steamroller diff --host HOST --from RUN_ID --to RUN_ID
```

## 1. Install the source command and completion

RHEL 10 is the recommended control-node platform; the currently exercised
baseline is RHEL 10.3. SteamRoller is also in operational use from a RHEL 8.10
source checkout and remains compatible with its system Python 3.6. RHEL 9 is
supported. Install the requirements with:

```bash
dnf install -y ansible-core python3 python3-pyyaml git openssh-clients \
  iputils bash-completion
```

```bash
cd /root/SteamRoller
./setup/manual/install-source-path.sh
source /root/.bashrc
```

Verify the installation:

```bash
command -v steamroller
steamroller version
```

Expected version:

```text
0.3.5
```

The installer can be run repeatedly. It replaces its managed `.bashrc` block
and creates a timestamped backup. It also installs the short command:

```text
/usr/local/bin/strl
```

`strl` accepts the same arguments and Bash completion as `steamroller`:

```bash
strl version
strl inventory list
strl precheck ORION-LAB -q -sk foreman
```

The installer stops without changing configuration if `strl` already belongs
to another program. Remove the managed block and short-command link with:

```bash
./setup/manual/install-source-path.sh --remove
source /root/.bashrc
```

## 2. Bash completion

Press `Tab` twice after commands and options:

```text
steamroller <Tab><Tab>
steamroller precheck <Tab><Tab>
steamroller reboot ENVIRONMENT --host <Tab><Tab>
steamroller precheck ENVIRONMENT -sk <Tab><Tab>
```

Completion suggests commands, environments, inventory hosts, SSH profiles,
report hosts, PRECHECK RUN IDs, and context-specific options.

## 3. SSH key profiles

Create one directory per identity beneath `ssh-keys/`:

```bash
mkdir -p ssh-keys/foreman
cp /secure/path/id_rsa_foreman_proxy ssh-keys/foreman/
chmod 700 ssh-keys ssh-keys/foreman
chmod 600 ssh-keys/foreman/id_rsa_foreman_proxy
```

Exactly one private key must exist inside each profile. Public `.pub` files are
ignored. With one private key across all profiles, selection is automatic.
With multiple profiles, select one using either form:

```bash
-sk foreman
--ssh-key foreman
```

A direct path remains valid:

```bash
--ssh-key /secure/path/id_ed25519
```

Environment variables:

```text
STEAMROLLER_SSH_KEY          default profile or key selector
STEAMROLLER_SSH_KEY_ROOT     alternate managed-key directory
```

## 4. Version

```bash
steamroller version
```

Prints the installed or checked-out SteamRoller version.

## 5. Inventory management

### Create an inventory

```bash
steamroller inventory create \
  -i ORION-LAB \
  -h velora-db-a01.ops.example \
  -h velora-db-a02.ops.example
```

Defaults:

```text
SSH port: 22
SSH user: root
```

Override both for all hosts in the command:

```bash
steamroller inventory create \
  -i NEBULA-LAB \
  -h caelix-app-a01.ops.example \
  -h caelix-app-a02.ops.example \
  -p 2222 \
  -u operator
```

Before writing, SteamRoller pings every hostname and extracts its IPv4 address.
The operation is atomic: one failure prevents the entire write.

### Add hosts

```bash
steamroller inventory add \
  -i ORION-LAB \
  -h velora-db-a03.ops.example \
  -h velora-db-a04.ops.example
```

`-p` and `-u` are supported as with `create`. Existing host aliases are rejected.

### Delete hosts

```bash
steamroller inventory del \
  -i ORION-LAB \
  -h velora-db-a03.ops.example \
  -h velora-db-a04.ops.example
```

Every requested host must already exist; otherwise no host is removed.

### List inventories

```bash
steamroller inventory list
```

### List inventory hosts and IP addresses

```bash
steamroller inventory list ORION-LAB
```

## 6. Doctor

```bash
steamroller doctor ORION-LAB
```

Checks local executables, readable configuration, and inventory syntax without
contacting managed hosts.

## 7. Effective configuration

```bash
steamroller config ORION-LAB
```

With no environment, `dev` is used:

```bash
steamroller config
```

Global settings are loaded from `config/steamroller.yml`. Optional settings in
`inventories/ENVIRONMENT/steamroller.yml` override global values for that
environment. Runtime-protected values such as report root and run ID cannot be
overridden by the environment file.

Default uptime levels are:

```yaml
steamroller_uptime_warning_days: 30
steamroller_uptime_high_days: 90
steamroller_uptime_critical_days: 200
```

The precheck reports `WARNING` from day 30, `HIGH WARNING` from day 90, and
`CRITICAL WARNING` from day 200. Every non-PASS uptime level includes the
complete suggested SteamRoller reboot command.

## 8. Connectivity

```bash
steamroller connectivity ORION-LAB -sk foreman
```

Quiet mode suppresses Ansible task output but always prints the final summary:

```bash
steamroller connectivity ORION-LAB -q -sk foreman
```

The command verifies SSH, Ansible Python, root execution, hostname, and FQDN
for every inventory host. Unreachable hosts remain visible as failures.

To check only one inventory host:

```bash
strl connectivity ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
```

Use `--host <Tab><Tab>` to list the hosts in the selected environment.

## 9. Precheck

```bash
steamroller precheck ORION-LAB -q -sk foreman
```

To precheck one host or a selected subset:

```bash
strl precheck ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
strl precheck ORION-LAB \
  --host velora-db-a01.ops.example \
  --host velora-app-a01.ops.example \
  -q -sk foreman
```

Each host name is validated against the inventory. Execution and the final
report include only the selected hosts.

Precheck is read-only unless `--repo-off` is explicitly supplied. It collects:

- RHEL release and package identity;
- running, installed, newest, and planned kernels;
- uptime severity and reboot requirement;
- RHSM/CDN/Satellite identity and repositories;
- DNF health and available updates;
- PostgreSQL RPMs, vendor, provenance, available versions, and service PGDATA;
- disk capacity, local-filesystem inode usage, fstab mounts, and read-only state;
- network and NetworkManager information;
- running, enabled, and failed systemd units;
- custom repository configuration files.

Managed-host OS policy accepts:

```text
RHEL 7.0 through RHEL 7.9 (precheck/assessment only)
RHEL 8.0 through RHEL 8.10
RHEL 9.x
```

Other distributions and versions outside these ranges are blocking failures.

On RHEL 7, SteamRoller automatically uses YUM, queries the `kernel` package,
checks RHSM/Satellite registration, and executes these read-only operations:

```bash
yum -q check
yum -q check-update
LC_ALL=C yum update --assumeno
```

The report records the complete simulation and states that the host is
assessment-only. The `steamroller update` command always refuses RHEL 7 hosts;
updates must be managed outside SteamRoller.

On RHEL 8/9, precheck also compares `dnf check` with the read-only
`dnf update --assumeno` result. Existing dependency findings become explained
warnings only when DNF resolves a valid update transaction. They remain visible
in terminal, text, and JSON reports. If transaction resolution fails, the
precheck remains blocking.

For `missing requires` findings, the summary extracts the missing capability
and suggests read-only provider searches, for example:

```bash
rpm -q --whatprovides "MFEcma(x86-64)"
yum provides "MFEcma(x86-64)"
```

SteamRoller never installs, removes, or repairs the vendor package during
precheck.

On RHEL 8 managed hosts, install `yum-utils` to provide the
`dnf needs-restarting -r` plug-in used for reboot hints:

```bash
dnf install -y yum-utils
```

If it is unavailable, precheck reports a warning. Post-update validation also
compares the running kernel with the newest installed kernel.

Result levels:

```text
PASS       all blocking checks passed
WARNING    operation may proceed after operator review
FAIL       one or more blocking conditions exist
```

Quiet aliases are equivalent:

```text
-q
--quiet
```

## 10. Precheck with repository quarantine

```bash
steamroller precheck ORION-LAB \
  --repo-off \
  -q \
  -sk foreman
```

This explicitly changes the managed host. For each non-allowed `.repo` file it:

1. creates a protected local backup;
2. creates `/etc/yum.repos.d/SteamRoller-RepoOff/RUN_ID/`;
3. moves the file into that remote directory;
4. runs the complete precheck against the resulting configuration;
5. reports every file moved.

## 11. Standalone repository quarantine

```bash
steamroller repo-off ORION-LAB -q -sk foreman
```

This performs only the explicit backup and quarantine operation. It does not
run the complete precheck afterward.

## 12. Controlled sequential reboot

Interactive execution:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  --host velora-db-a02.ops.example \
  -sk foreman
```

Each hostname must be an exact alias from the selected inventory. SteamRoller
shows the ordered target list and asks the operator to type:

```text
REBOOT velora-db-a01.ops.example velora-db-a02.ops.example
```

Non-interactive execution requires explicit authorization:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --confirm \
  -q
```

Change the default 900-second timeout:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  --timeout 1200 \
  -sk foreman
```

Safety behavior:

- one or more explicitly selected inventory hosts are accepted;
- every host requires a separate `--host` option;
- hosts are processed sequentially with Ansible `serial: 1`;
- active `dnf`, `yum`, or `rpm` blocks reboot;
- missing mandatory fstab mounts block reboot;
- PRE evidence is written before changing state;
- SSH return and boot-ID change are verified;
- mounts, kernel, uptime, and failed units are checked after reboot;
- newly failed units produce a failed result.

There is no `--all` reboot option in version 0.3.5; SteamRoller never expands
the command to the complete inventory implicitly.

## 13. Interactive single-host DNF update

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman
```

The environment and host are available through Bash completion. Update accepts
one exact inventory host only and requires a real interactive terminal. It does
not support `-q`, `--quiet`, or an automatic confirmation option.

SteamRoller first executes the complete precheck against the selected host. A
precheck `FAIL` stops the operation; `PASS` and reviewed `WARNING` results may
continue. DNF then displays its normal package transaction and asks:

```text
Is this ok [y/N]:
```

Answer `y` to authorize package changes or press Enter/answer `n` to cancel.
Afterward SteamRoller records the transaction, DNF history, remaining updates,
kernel state, reboot requirement, package consistency, and newly failed
systemd units. It never reboots automatically. The final report prints a
complete interactive `steamroller reboot` command for the updated host,
including the SSH key selector when one was supplied.

### Force reviewed policy failures

Run the normal update first. If its precheck stops on a reviewed false positive,
repeat it with either `-F` or `--force` (`--Force` is also accepted):

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  -F
```

SteamRoller reruns the complete precheck, separates overridable findings from
hard blockers, and shows everything that would be ignored. If no hard blocker
is present, it requires the exact interactive confirmation:

```text
FORCE UPDATE velora-db-a01.ops.example
```

The native DNF `[y/N]` confirmation is still required afterward. The report is
marked `FORCED`, lists every overridden finding, and has a minimum result of
`WARNING`.

Typical overridable findings include custom repository policy, expected
Satellite-value mismatches, PostgreSQL inventory collection, and a mandatory
fstab mount detected as read-only. A missing mandatory mount is never
overridable. A read-only critical filesystem (`/`, `/boot`, `/boot/efi`, `/var`,
`/var/log`, or `/tmp`) also remains a hard blocker.

Other hard blockers include insufficient free space or inodes, unsupported OS,
failed mandatory collection, unavailable required repositories, update-query
failure, and an active `dnf`, `yum`, or `rpm` process.

### Accept a known pre-existing DNF check finding

Do not use generic force for dependency health. If `dnf check` reports a known
pre-existing vendor dependency but `dnf update --assumeno` can resolve a valid
transaction, use the dedicated exception:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --allow-dnf-check-failure
```

SteamRoller reruns `dnf check`, retains every dependency finding, executes
`LC_ALL=C dnf update --assumeno`, and writes `dnf-update-assumeno.txt`. A
failed simulation stops the operation. A successful simulation requires the
exact confirmation:

```text
ALLOW DNF CHECK velora-db-a01.ops.example
```

The real `dnf update` remains interactive and still asks `Is this ok [y/N]`.
The report is marked `DNF_CHECK_EXCEPTION` and cannot finish as `PASS`. After
the transaction, an unchanged accepted finding remains a warning; any new DNF
dependency finding is a failure.

### Protect a customized PostgreSQL systemd unit

Some legacy systems contain local changes directly in:

```text
/usr/lib/systemd/system/postgresql.service
```

Back up the unit and report changes without restoring it:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --preserve-postgresql-unit backup
```

Explicitly restore a unit that RPM verification identified as customized:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --preserve-postgresql-unit restore
```

Both modes create protected local and remote evidence, capture `systemctl cat`,
record the owning RPM, calculate checksums, and produce a unified difference.
`restore` runs `systemctl daemon-reload` and `systemd-analyze verify` after
copying the customized unit back. It does not restart PostgreSQL.

Tab completion is available for the mode:

```bash
steamroller update ORION-LAB --host velora-db-a01.ops.example \
  --preserve-postgresql-unit <TAB><TAB>
```

Expected suggestions:

```text
backup  restore
```

The remote backup is stored with mode `0600` at:

```text
/var/lib/steamroller/backups/postgresql-unit/RUN_ID/postgresql.service
```

The local report can contain:

```text
postgresql-unit-before.service
postgresql-unit-before.txt
postgresql-unit-after-update.service
postgresql-unit-after-update.txt
postgresql-unit-restored.service
postgresql-unit-restored.txt
postgresql-unit.diff
```

The `restored` files are created only when restoration is necessary and
successful. If DNF is cancelled, SteamRoller retains the backup but does not
perform an unnecessary restore. A failed copy, checksum comparison, systemd
reload, or unit validation makes the update result `FAIL`.

Restoring the complete vendor unit is a compatibility measure. The recommended
permanent solution is to migrate local directives to:

```text
/etc/systemd/system/postgresql.service.d/override.conf
```

## 14. Report status

```bash
steamroller status
```

This lists every report stored on the control node. To list only the reports
for one host, use:

```bash
steamroller status --host db-a01.ops.example
```

Host-name completion is populated from the existing report directories:

```bash
steamroller status --host <TAB><TAB>
```

Shows server, local execution time, UTC run ID, and operation type. Types
include `CONNECTIVITY`, `PRECHECK`, `REPO-OFF`, `REBOOT`, `DNF-UPDATE`, and
incomplete runs.

Reports from a source checkout are stored in:

```text
reports/SERVER_NAME/RUN_ID/
```

### Compare two explicit precheck reports

The host and both RUN IDs are mandatory:

```bash
steamroller diff --host db-a01.ops.example \
  --from 20261218T090000Z \
  --to 20261219T090000Z
```

SteamRoller performs no automatic latest-run selection. It validates that the
two RUN IDs are different, exist under the selected host, contain
`precheck.txt`, and have readable `summary.json` files. The comparison is
local and never contacts the managed host.

The output always identifies `FROM RUN ID` and `TO RUN ID`. It compares the
structured operational state while excluding run ID, timestamp, duration,
suggested reboot command, and run-specific report paths. Tab completion is
available for report hosts and their PRECHECK RUN IDs:

```bash
steamroller diff --host <TAB><TAB>
steamroller diff --host db-a01.ops.example --from <TAB><TAB>
```

## 15. Satellite environment expectations

Create an optional environment configuration:

```bash
cp inventories/dev/steamroller.yml.example \
   inventories/ORION-LAB/steamroller.yml
```

Example:

```yaml
---
steamroller_registration_mode: auto
steamroller_expected_satellite_server: astrion-sat-a01.ops.example
steamroller_expected_consumer_name: ""
steamroller_expected_organization: ExampleOrg
steamroller_expected_lifecycle_environment: Testing
steamroller_expected_content_view: Red_Hat_9_8
steamroller_required_repositories:
  - rhel-9-for-x86_64-baseos-rpms
  - rhel-9-for-x86_64-appstream-rpms
```

For a RHEL 8 environment, use the corresponding repository IDs instead:

```yaml
steamroller_required_repositories:
  - rhel-8-for-x86_64-baseos-rpms
  - rhel-8-for-x86_64-appstream-rpms
```

Satellite custom repository IDs can differ. Always copy the exact values shown
by `subscription-manager repos --list-enabled` on the managed host.

An empty expected consumer name means that each discovered Satellite consumer
name is compared automatically with that host's FQDN. Both values and the
validation mode remain visible in the report.

## 16. Standalone Satellite diagnostic

Run directly on a managed host:

```bash
sudo ./scripts/test_satellite_check.sh
```

This is a focused diagnostic. The normal remote workflow is `steamroller
precheck`.

## 17. Exit behavior

- `0`: requested operation and fleet result succeeded;
- non-zero: invalid local configuration, unreachable host, failed check,
  cancelled reboot or update, Ansible failure, or failed post-operation
  validation.

Always inspect the final summary and referenced report directory before
continuing with maintenance.
