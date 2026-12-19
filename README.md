# SteamRoller

[README italiano](README.it.md)

<p align="center">
  <img src="docs/assets/steamroller-banner.jpeg"
       alt="SteamRoller automated RHEL validation"
       width="900">
</p>

SteamRoller is an operator-oriented Ansible tool for assessing remote Red Hat
Enterprise Linux 7.0-7.9, RHEL 8.0-8.10, and RHEL 9 systems. RHEL 10 is the
recommended control-node platform. Current operational use includes RHEL 8.10
and RHEL 10.3 control nodes. It provides
multi-host prechecks, persistent evidence, repository safety controls, and a
confirmed sequential multi-host reboot workflow.

Current version: **0.3.5**

## Highlights

- multi-host inventories with built-in create, add, delete, and list commands;
- SSH connectivity and root-execution validation;
- dedicated SSH key profiles with automatic private-key discovery;
- RHEL, kernel, uptime, DNF/RPM, disk, local-filesystem inode, fstab, network, and systemd checks;
- Red Hat CDN and Satellite auto-detection, including Simple Content Access;
- Satellite Organization, Lifecycle Environment, Content View, and repository evidence;
- custom `.repo` detection and explicit repository quarantine with local backup;
- PostgreSQL package, provenance, and available-version reporting;
- PostgreSQL service PGDATA reporting with non-default path warnings;
- controlled sequential reboot of one or more selected inventory hosts with
  per-host PRE/POST validation;
- interactive DNF update of exactly one inventory host with native confirmation;
- readable fleet summaries plus per-host text and JSON reports;
- Bash completion for commands, inventories, hosts, options, and SSH profiles;
- optional host-scoped connectivity, precheck, and repository checks using a
  repeatable `--host` selector;
- inode thresholds applied only to local filesystems, with remote mounts listed
  as excluded evidence;
- complete `dnf check` dependency errors displayed in the terminal summary.
- explicit comparison of two operator-selected precheck RUN IDs.

Precheck compares package-health findings with a read-only package transaction
simulation. If `dnf check` reports an existing dependency issue but
`dnf update --assumeno` resolves a valid transaction, the finding is retained
as an explained `WARNING` instead of a blocking failure. A failed simulation
or update query remains `FAIL`. The real update still requires the explicit
`--allow-dnf-check-failure` authorization.
For missing requirements, the summary includes `rpm --whatprovides` and the
appropriate `yum/dnf provides` command as possible remediation guidance.

SteamRoller does **not** perform unattended fleet updates, change Satellite
assignments, or coordinate clusters and HA applications.

## Requirements

Control node:

- RHEL 10 recommended;
- currently exercised on RHEL 10.3 and RHEL 8.10 control nodes;
- RHEL 9 remains supported;
- Ansible Core;
- Python 3 and PyYAML;
- OpenSSH client and `ping`;
- Git for source-based installation.

RHEL 8.10 is used as a source-based compatibility control node. SteamRoller
scripts remain compatible with its system Python 3.6. New control-node
installations should prefer RHEL 10 unless an existing operational constraint
requires RHEL 8.10.

### Recommended RHEL 10 control-node installation

Verify release, registration, and enabled repositories:

```bash
cat /etc/redhat-release
subscription-manager identity
subscription-manager status
dnf repolist --enabled
```

Install the source-workflow requirements:

```bash
dnf install -y \
  ansible-core \
  python3 \
  python3-pyyaml \
  git \
  openssh-clients \
  iputils \
  bash-completion
```

Download and activate SteamRoller:

```bash
cd /root
git clone https://github.com/markhawks/SteamRoller.git
cd SteamRoller
./setup/manual/install-source-path.sh
source /root/.bashrc
steamroller version
```

The currently exercised recommended baseline is RHEL 10.3. The generic RHEL
10 procedure intentionally avoids pinning SteamRoller to one minor release.

### RHEL 8.10 compatibility control-node mini-HOWTO

Confirm the RHEL release and registration:

```bash
cat /etc/redhat-release
subscription-manager identity
subscription-manager status
```

For a host registered directly with Red Hat CDN, enable BaseOS and AppStream:

```bash
subscription-manager repos \
  --enable=rhel-8-for-x86_64-baseos-rpms \
  --enable=rhel-8-for-x86_64-appstream-rpms
```

On a Satellite-managed host, provide those repositories through its Content
View instead of enabling CDN repositories manually. Verify the enabled content:

```bash
dnf repolist --enabled
```

Install the required RPM packages:

```bash
dnf install -y \
  ansible-core \
  python3 \
  python3-pyyaml \
  git \
  openssh-clients \
  iputils \
  bash-completion
```

Install `rpm-build` only when RPM development tools are needed:

```bash
dnf install -y rpm-build
```

Download and register the source command:

```bash
cd /root
git clone https://github.com/markhawks/SteamRoller.git
cd SteamRoller
./setup/manual/install-source-path.sh
source /root/.bashrc
```

Validate the installation:

```bash
python3 --version
ansible --version
python3 -c 'import yaml; print(yaml.__version__)'
steamroller version
steamroller inventory list
```

Expected SteamRoller version:

```text
0.3.5
```

Managed hosts:

- RHEL 7.0 through RHEL 7.9 for read-only assessment;
- RHEL 8.0 through RHEL 8.10, or RHEL 9.x, for assessment and update;
- SSH access;
- Python available to Ansible;
- root access, currently used directly by the initial release.

For RHEL 8 managed hosts, BaseOS and AppStream must be available from Red Hat
CDN or Satellite, and `subscription-manager`, DNF, RPM, systemd, `findmnt`, and
the normal RHEL Python runtime must be present. Environment-specific required
repository IDs should match the host major version; do not apply RHEL 9 repo
IDs to RHEL 8 inventories.

Install the reboot-hint plug-in on RHEL 8 managed hosts when it is not already
present:

```bash
dnf install -y yum-utils
```

SteamRoller also compares the running kernel with the newest installed kernel,
so a kernel-driven reboot requirement remains visible even if the plug-in
returns an unreliable result.

RHEL 7 uses YUM and the `kernel` RPM. Its precheck runs `yum check`,
`yum check-update`, and the read-only `yum update --assumeno` simulation. The
report includes RHSM/Satellite state and clearly marks the host as
assessment-only. `steamroller update` is intentionally not supported on RHEL 7.

## Quick start from source

```bash
git clone https://github.com/markhawks/SteamRoller.git
cd SteamRoller

./setup/manual/install-source-path.sh
source /root/.bashrc

steamroller version
```

The installer adds the current checkout to root's `PATH`, enables Bash
completion, installs the `strl` short command, creates a timestamped `.bashrc`
backup, and is safe to run again.

Both command names are equivalent:

```bash
steamroller version
strl version

strl inventory list
strl precheck ORION-LAB -q -sk foreman
```

Run a check on only one inventory host with `--host`:

```bash
strl connectivity ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
strl precheck ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
```

Repeat `--host` to check a selected subset. SteamRoller validates every name
against the inventory and limits both execution and the final report to the
selected hosts. Bash completion suggests inventory host names after `--host`.

For source installations, `strl` is a managed symbolic link:

```text
/usr/local/bin/strl -> PROJECT_ROOT/bin/steamroller
```

The installer refuses to overwrite an existing `strl` command that it does
not manage. Check for a collision before installation with:

```bash
command -v strl
type -a strl
dnf provides '*/bin/strl'
```

Running the installer with `--remove` removes both the managed Bash block and
the managed `strl` link. RPM installations provide `/usr/bin/steamroller` and
`/usr/bin/strl`.

Create an inventory:

```bash
steamroller inventory create -i ORION-LAB \
  -h velora-db-a01.ops.example \
  -h velora-db-a02.ops.example
```

Create an SSH key profile:

```bash
mkdir -p ssh-keys/foreman
cp /secure/path/id_rsa_foreman_proxy ssh-keys/foreman/
chmod 700 ssh-keys ssh-keys/foreman
chmod 600 ssh-keys/foreman/id_rsa_foreman_proxy
```

Run connectivity and precheck:

```bash
steamroller connectivity ORION-LAB -q -sk foreman
steamroller precheck ORION-LAB -q -sk foreman
```

If only one managed private key exists, `-sk foreman` can be omitted.

## Safe mutating operations

Normal precheck is read-only. Repository quarantine is performed only when the
operator explicitly requests it:

```bash
steamroller repo-off ORION-LAB -q -sk foreman

# Or quarantine first, then run precheck:
steamroller precheck ORION-LAB --repo-off -q -sk foreman
```

This backs up custom `.repo` files locally before moving them beneath
`/etc/yum.repos.d/SteamRoller-RepoOff/RUN_ID/` on the managed host.

Reboot accepts one or more exact inventory hosts and asks for one confirmation
containing the complete ordered host list unless `--confirm` is supplied:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  --host velora-db-a02.ops.example \
  -sk foreman
```

Hosts are rebooted sequentially (`serial: 1`). SteamRoller never interprets
reboot as an entire-inventory operation; every target must be supplied with
its own `--host` option.

An update also targets exactly one host. It runs the full precheck first,
stops on any blocking failure, then displays the native DNF transaction and
requires the operator to answer DNF's `Is this ok [y/N]` prompt:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman
```

The update command requires an interactive terminal, has no quiet mode, saves
the DNF transaction log, performs post-update validation, and never reboots
the host automatically. Its final summary prints the complete SteamRoller
reboot command for that host.

After reviewing a failed first pass, policy findings can be explicitly
overridden with `-F` or `--force`:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --force
```

SteamRoller displays every overridden finding and requires the operator to type
`FORCE UPDATE HOST`. Missing mounts, insufficient disk space, DNF/RPM health or
locking failures, unsupported systems, unavailable required repositories, and
collection failures remain hard blockers. A mandatory fstab mount reported as
read-only is overridable; a critical filesystem such as `/` or `/boot` being
read-only remains blocking. Forced runs can never finish as `PASS`.

A known pre-existing `dnf check` dependency finding has a separate, narrower
exception. After reviewing the normal failed precheck, run:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --allow-dnf-check-failure
```

SteamRoller preserves the original finding, runs `dnf update --assumeno`, and
continues only when DNF resolves a valid transaction. The operator must type
`ALLOW DNF CHECK HOST`; the native DNF confirmation is still required. The
final result is at least `WARNING`, and any new post-update dependency finding
remains a blocking failure.

For legacy installations that modified the vendor PostgreSQL systemd unit,
SteamRoller can preserve it during the update:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --preserve-postgresql-unit restore
```

Use `backup` instead of `restore` to collect the original unit and a diff
without replacing the newly installed vendor file. Long term, custom settings
should be moved to `/etc/systemd/system/postgresql.service.d/override.conf`.

The option values are available with Tab completion:

```bash
steamroller update ORION-LAB --host velora-db-a01.ops.example \
  --preserve-postgresql-unit <TAB><TAB>
# backup  restore
```

`restore` is deliberately explicit. SteamRoller restores the file only when
RPM verification identifies it as locally modified (or when the file is not
owned by an RPM). It verifies the restored checksum, reloads systemd, validates
the unit, and reports a failure if any of those checks fail. It does not restart
the database service.

## Reports

Source checkouts store reports beneath:

```text
reports/SERVER_NAME/RUN_ID/
```

Precheck evidence includes `precheck.txt`, `summary.json`, `checks.json`,
filesystem, mount, kernel, network, repository, Satellite, systemd, update, and
PostgreSQL details. Update runs add the complete DNF transaction and postcheck;
reboot runs preserve evidence before reboot and create a POST validation
report after the host returns.

With PostgreSQL unit protection enabled, the update report also contains the
unit before and after DNF, metadata, `systemctl cat` evidence, a unified diff,
and—when requested—the restored unit.

List runs with:

```bash
steamroller status
```

Filter the local report list by host when needed:

```bash
steamroller status --host db-a01.ops.example
```

Compare two explicit precheck runs for the same host:

```bash
steamroller diff --host db-a01.ops.example \
  --from 20261218T090000Z \
  --to 20261219T090000Z
```

`--host`, `--from`, and `--to` are mandatory. SteamRoller never chooses runs
automatically. Both RUN IDs are always printed in the comparison header.

## Configuration and security

- global defaults: `config/steamroller.yml`;
- inventories: `inventories/ENVIRONMENT/hosts.yml`;
- optional environment settings: `inventories/ENVIRONMENT/steamroller.yml`;
- managed SSH profiles: `ssh-keys/PROFILE/PRIVATE_KEY`;
- real inventories, reports, backups, and private keys are excluded from Git;
- SSH host-key checking remains enabled;
- repository files are never moved without an explicit operator option.

Display effective settings with:

```bash
steamroller config ENVIRONMENT
```

Default uptime thresholds are 30 days for `WARNING`, 90 days for
`HIGH WARNING`, and 200 days for `CRITICAL WARNING`. From the first warning
threshold, precheck reports include a complete suggested reboot command.

## Documentation

- [README italiano](README.it.md)
- [Complete command HOWTO](docs/HOWTO.md)
- [Guida operativa completa in italiano](docs/HOWTO.it.md)
- [Project status](PROJECT_STATUS.md)
- [Version 0.3.5 release notes](docs/RELEASE_NOTES_0.3.5.md)
- [Version 0.3.4 release notes](docs/RELEASE_NOTES_0.3.4.md)
- [Version 0.3.3 release notes](docs/RELEASE_NOTES_0.3.3.md)
- [Version 0.3.2 release notes](docs/RELEASE_NOTES_0.3.2.md)
- [Version 0.3.1 release notes](docs/RELEASE_NOTES_0.3.1.md)
- [Version 0.3.0 release notes](docs/RELEASE_NOTES_0.3.0.md)
- [Version 0.2.0 release notes](docs/RELEASE_NOTES_0.2.0.md)
- [Manual setup utilities](setup/README.md)

## Planned installed layout

```text
/opt/steamroller/                    application code
/etc/steamroller/                    configuration
/etc/steamroller/inventories/        inventories
/etc/steamroller/ssh-keys/           managed SSH identities
/var/lib/steamroller/reports/        persistent evidence
/var/log/steamroller/                operational logs
/usr/bin/steamroller                 operator entry point
```

RPM production and installation validation remain deferred until the
source-based 0.3 series is accepted on real customer systems.

## License

Copyright (C) 2026 markhawks and SteamRoller contributors.

SteamRoller is free software licensed under the GNU Affero General Public
License, version 3 or any later version (`AGPL-3.0-or-later`). It is distributed
without warranty. See [LICENSE](LICENSE) for the complete terms.
