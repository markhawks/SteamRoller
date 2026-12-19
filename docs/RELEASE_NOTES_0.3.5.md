# SteamRoller 0.3.5 Release Notes

Release date: 2026-12-19

SteamRoller 0.3.5 adds an explicit, local comparison of two PRECHECK reports,
host-filtered report status, and PostgreSQL service PGDATA evidence.

## Explicit precheck comparison

```bash
steamroller diff --host node-a.example.test \
  --from 20261218T090000Z \
  --to 20261219T090000Z
```

- `--host`, `--from`, and `--to` are mandatory;
- SteamRoller never selects the latest runs automatically;
- both RUN IDs must be different PRECHECK reports belonging to the selected
  host;
- both RUN IDs are always displayed in the result;
- comparison uses local `summary.json` evidence and never contacts a managed
  host;
- timestamps, duration, run-specific paths, and other volatile metadata are
  excluded;
- operational changes are printed with their structured field path and FROM/TO
  values;
- Bash completion suggests report hosts and valid PRECHECK RUN IDs.

## Report status

```bash
steamroller status --host node-a.example.test
```

The existing status table can now be filtered by an exact, case-insensitive
host name. Calling `steamroller status` without options retains the original
all-reports behavior.

## PostgreSQL PGDATA evidence

Precheck reads the effective `postgresql.service` definition and reports its
configured PGDATA. `/var/lib/pgsql/data` passes as the default; another or
undetectable value is a non-blocking warning. The check does not follow links,
inspect storage, or change the managed host.

## Upgrade from a source checkout

```bash
cd /root/SteamRoller
git pull
./setup/manual/install-source-path.sh
source /root/.bashrc
strl version
```

Expected output:

```text
0.3.5
```
