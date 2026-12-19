# SteamRoller Session Handoff

Prepared: 2026-12-19

Version-specific closure history is stored in
`docs/session-history/v0.3.5.md`. At every future session closure, append a
dated entry to the current version file. When the version changes, create a
new `docs/session-history/vVERSION.md` file and preserve older files unchanged.

## Current release

- Version: `0.3.5`
- Branch: `main`
- License: AGPL-3.0-or-later
- Recommended control node: RHEL 10; current operational use includes RHEL
  10.3 and RHEL 8.10 control nodes.
- Managed-host policy: RHEL 7.0-7.9 assessment-only; RHEL 8.0-8.10 and RHEL
  9.x assessment/update.

## Latest completed work

- official `strl` short command with Bash completion;
- repeatable `--host` filtering for connectivity, precheck, and repository
  quarantine;
- RHEL 8 managed-host policy and Python 3.6-compatible control scripts;
- safe inode processing when Ansible omits inode facts;
- remote filesystems excluded from inode thresholds and listed in reports;
- detailed `dnf check` failures included in terminal summaries.
- dedicated audited acceptance of a known `dnf check` finding, with mandatory
  `dnf update --assumeno` validation and post-update comparison.
- RHEL 7 precheck through YUM, read-only `yum update --assumeno`, Satellite
  evidence, `kernel` RPM handling, and an explicit SteamRoller update block.
- RHEL 8/9 precheck comparison of `dnf check` with `dnf update --assumeno`;
  resolvable pre-existing findings are warnings, while failed simulations and
  new post-update findings remain blocking.

## Version 0.3.5 work

The following changes are included in version `0.3.5`:

- precheck reads the effective `postgresql.service` definition with
  `systemctl cat`;
- the configured `Environment=PGDATA` value is included in terminal output,
  `precheck.txt`, `postgresql.txt`, `summary.json`, and `checks.json`;
- `/var/lib/pgsql/data` is classified as the default and passes;
- a different or undetectable PGDATA value is reported as a non-blocking
  warning;
- the check does not resolve symbolic links, inspect storage, or change the
  managed host;
- `tests/postgresql_data_directory_policy.yml` validates default and
  non-default behavior.
- `status --host HOST` filters the local report table by host without
  contacting managed systems;
- status host matching is case-insensitive and Bash completion proposes hosts
  found in existing report directories;
- `tests/test_list_reports.py` covers filtered and unfiltered report listing.
- `diff --host HOST --from RUN_ID --to RUN_ID` compares exactly two explicit
  PRECHECK reports and never chooses runs automatically;
- both RUN IDs are mandatory, validated, and always displayed in the result;
- volatile report metadata is excluded while structured operational changes
  remain visible;
- Bash completion proposes report hosts and their PRECHECK RUN IDs;
- `tests/test_compare_reports.py` covers mandatory arguments, validation,
  normalization, and successful comparison.

## Documentation and publication state

- GitHub release `v0.3.5` is public and uses
  `docs/RELEASE_NOTES_0.3.5.md`;
- `README.md` and `README.it.md` document the same current version and control-
  node policy;
- RHEL 10 is the recommended control node, with RHEL 10.3 as the currently
  exercised recommended baseline;
- RHEL 8.10 is in current operational use through the source/Python 3.6
  compatibility workflow; RHEL 9 remains supported;
- `docs/HOWTO.md` and `docs/HOWTO.it.md` contain matching 17-section indexes,
  the complete command synopsis, current options, and version `0.3.5`;
- RPM metadata includes both README and HOWTO languages as documentation;
- all public examples use fictitious names under reserved example domains.

## Open operational investigation

- One Satellite-managed host reports its RHSM consumer name as an IPv4 address
  while the operating-system FQDN is a DNS name.
- SteamRoller correctly blocks the normal update because an empty
  `steamroller_expected_consumer_name` enables automatic FQDN comparison.
- Next session should compare `hostname -f`, DNS and `/etc/hosts`, RHSM facts,
  `subscription-manager identity`, and the Satellite Content Host UUID.
- Do not unregister or clean RHSM until the activation key, organization,
  lifecycle environment, content view, and possible duplicate Content Host
  have been verified.
- A per-host `steamroller_expected_consumer_name` override or audited `-F` update
  is available only after the IP-based consumer identity has been confirmed as
  intentional.

## Verification

Run before continuing development:

```bash
bash tests/static_checks.sh
ansible-playbook --syntax-check playbooks/00-connectivity.yml
ansible-playbook --syntax-check playbooks/10-precheck.yml
ansible-playbook --syntax-check playbooks/15-repo-off.yml
ansible-playbook -i localhost, tests/postgresql_data_directory_policy.yml
python3 -m unittest tests/test_list_reports.py
python3 -m unittest tests/test_compare_reports.py
```

## Next priorities

1. Validate the complete workflow against representative RHEL 8 managed hosts.
2. Validate PostgreSQL unit `backup` and `restore` on a non-production host.
3. Expand negative-path testing for DNF locks and damaged RPM dependencies.
4. Build and test the first RPM on a clean RHEL 10 control node, then repeat
   compatibility validation on RHEL 8.10 and RHEL 9.
5. Define report retention and backup policy.

Do not commit real inventories, reports, repository backups, or private SSH
keys. Runtime and customer-specific paths are already covered by `.gitignore`.
Never copy customer names, domains, hostnames, IP addresses, environment names,
or report contents into public documentation, examples, tests, commits, tags,
or release assets. Always replace operational evidence with fictitious names
under reserved example domains and documentation address ranges.
