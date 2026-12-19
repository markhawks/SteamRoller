# SteamRoller Session History

This directory preserves development-session closure history by SteamRoller
version.

## File convention

```text
vMAJOR.MINOR.PATCH.md
```

Each version has one file. Every session closure performed while that version
is current appends a dated entry to the corresponding file. A new SteamRoller
version starts a new history file; previous version files remain unchanged.

`SESSION_HANDOFF.md` remains the concise current-state document used to resume
work. Version history files preserve completed work, important decisions,
verification performed, publication state, and remaining work.

## Privacy rule

Never include customer names, domains, hostnames, IP addresses, environment
names, private repository identifiers, credentials, private keys, or report
contents. Operational examples must use reserved example domains and
documentation address ranges.
