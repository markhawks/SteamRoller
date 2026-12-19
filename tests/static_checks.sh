#!/usr/bin/bash
set -o errexit
set -o nounset
set -o pipefail

readonly project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

required_files=(
    ansible.cfg
    bin/steamroller
    inventories/dev/hosts.yml
    inventories/dev/steamroller.yml.example
    playbooks/00-connectivity.yml
    playbooks/10-precheck.yml
    playbooks/11-precheck-repo-off.yml
    playbooks/15-repo-off.yml
    playbooks/20-reboot.yml
    roles/connectivity/tasks/main.yml
    roles/precheck/tasks/main.yml
    roles/precheck/templates/precheck.txt.j2
    roles/repo_quarantine/tasks/main.yml
    roles/reboot_host/tasks/main.yml
    scripts/render_summary.py
    scripts/show_config.py
    scripts/validate_config.py
    scripts/list_reports.py
    scripts/compare_reports.py
    scripts/manage_inventory.py
    scripts/resolve_ssh_key.py
    scripts/inventory_hostnames.py
    scripts/run_dnf_update.py
    scripts/check_python36_syntax.py
    scripts/test_satellite_check.sh
    setup/manual/install-source-path.sh
    setup/README.md
    README.it.md
    completions/steamroller.bash
    ssh-keys/README.md
    docs/HOWTO.md
    docs/HOWTO.it.md
    docs/session-history/README.md
    docs/session-history/v0.3.5.md
    docs/RELEASE_NOTES_0.2.0.md
    docs/RELEASE_NOTES_0.3.0.md
    docs/RELEASE_NOTES_0.3.1.md
    docs/RELEASE_NOTES_0.3.2.md
    docs/RELEASE_NOTES_0.3.3.md
    docs/RELEASE_NOTES_0.3.4.md
    docs/RELEASE_NOTES_0.3.5.md
    packaging/rpm/steamroller.spec
    tests/test_dnf_update.py
    tests/test_list_reports.py
    tests/test_compare_reports.py
    tests/managed_os_policy.yml
    tests/rhel7_precheck_policy.yml
    tests/inode_mount_policy.yml
    tests/dnf_check_detail_policy.yml
    tests/postgresql_data_directory_policy.yml
)

for required_file in "${required_files[@]}"; do
    [[ -f "$required_file" ]] || {
        printf 'Missing required file: %s\n' "$required_file" >&2
        exit 1
    }
done

forbidden_identifiers='mena''rini|mcd''lnx|men''lnx|mcd''l|10[.]1[.]2[.]70|192[.]168[.]124[.]98|rh98''virt|server0''[1-9]|app0''[1-9]|alfresco-?''dev|ipm-''dev|idm-prod(-lux)?|netbackup-prod'
publishable_paths=(
    .gitignore LICENSE Makefile PROJECT_STATUS.md README.md README.it.md SESSION_HANDOFF.md
    STEAMROLLER_PROJECT_EN.md VERSION ansible.cfg bin completions config docs
    packaging playbooks roles scripts setup tests ssh-keys/README.md
    inventories/dev/hosts.yml.example inventories/dev/steamroller.yml.example
    inventories/dev/group_vars/all.yml
)
if grep -REin \
    --exclude='static_checks.sh' \
    "$forbidden_identifiers" \
    "${publishable_paths[@]}"; then
    printf 'Publishable source contains forbidden customer or legacy identifiers.\n' >&2
    exit 1
fi

mutating_package_actions="$(grep -REn --include='*.yml' --include='*.yaml' \
    'ansible\.builtin\.(dnf|yum):|(^|[[:space:]])(dnf|yum)[[:space:]]+(update|upgrade)' \
    playbooks roles | grep -v -- '--assumeno' || true)"
if [[ -n "$mutating_package_actions" ]]; then
    printf '%s\n' "$mutating_package_actions"
    printf 'Phase 1 must not contain package update actions.\n' >&2
    exit 1
fi

reboot_action_files="$(grep -REl --include='*.yml' --include='*.yaml' \
    'ansible\.builtin\.reboot:' playbooks roles || true)"
[[ "$reboot_action_files" == "roles/reboot_host/tasks/main.yml" ]] || {
    printf 'Reboot actions are permitted only in the controlled reboot role.\n' >&2
    exit 1
}

grep -q 'steamroller_registration_mode: auto' inventories/dev/group_vars/all.yml
grep -q 'steamroller_cluster_check_enabled: false' inventories/dev/group_vars/all.yml
grep -q '/opt/steamroller' packaging/rpm/steamroller.spec
grep -q '%config(noreplace)' packaging/rpm/steamroller.spec
grep -q -- '--private-key' bin/steamroller
grep -q -- '--ssh-key' bin/steamroller
grep -q -- '-q|--quiet' bin/steamroller
grep -q -- 'reboot ENVIRONMENT --host HOST' bin/steamroller
grep -q -- 'precheck ENVIRONMENT \[--host HOST' bin/steamroller
grep -q -- 'connectivity ENVIRONMENT \[--host HOST' bin/steamroller
grep -q -- 'repo-off ENVIRONMENT \[--host HOST' bin/steamroller
grep -q 'serial: 1' playbooks/20-reboot.yml
grep -q 'suggested_reboot_command' roles/precheck/tasks/main.yml
grep -q "% free (" roles/precheck/tasks/main.yml
grep -q '^steamroller_uptime_warning_days: 30$' config/steamroller.yml
grep -q '^steamroller_uptime_high_days: 90$' config/steamroller.yml
grep -q '^steamroller_uptime_critical_days: 200$' config/steamroller.yml
grep -q -- 'update ENVIRONMENT --host HOST' bin/steamroller
grep -q -- 'status \[--host HOST\]' bin/steamroller
grep -q -- 'diff --host HOST --from RUN_ID --to RUN_ID' bin/steamroller
grep -q -- '--preserve-postgresql-unit' bin/steamroller
grep -q -- '--allow-dnf-check-failure' bin/steamroller
grep -q -- '-F|--force|--Force' bin/steamroller
grep -q 'Suggested reboot command' scripts/render_summary.py
grep -q 'POSTGRESQL DETAILS' roles/precheck/templates/precheck.txt.j2
grep -q 'postgresql.txt' roles/precheck/tasks/main.yml
grep -q 'Configured data directory' roles/precheck/templates/precheck.txt.j2
grep -qx '0.3.5' VERSION
grep -q '^Version:[[:space:]]*0.3.5$' packaging/rpm/steamroller.spec
grep -q 'Current version: \*\*0.3.5\*\*' README.md
grep -q '# SteamRoller 0.3.5' docs/HOWTO.it.md
grep -q 'Indice degli argomenti e dei comandi' docs/HOWTO.it.md
grep -q 'Topics and command index' docs/HOWTO.md
grep -q 'steamroller diff --host' docs/HOWTO.it.md
for operator_guide in docs/HOWTO.md docs/HOWTO.it.md; do
    grep -q 'steamroller version' "$operator_guide"
    grep -q 'steamroller doctor ENVIRONMENT' "$operator_guide"
    grep -q 'steamroller config \[ENVIRONMENT\]' "$operator_guide"
    grep -q 'steamroller inventory {create|add|del|list}' "$operator_guide"
    grep -q 'steamroller connectivity ENVIRONMENT' "$operator_guide"
    grep -q 'steamroller precheck ENVIRONMENT' "$operator_guide"
    grep -q 'steamroller repo-off ENVIRONMENT' "$operator_guide"
    grep -q 'steamroller reboot ENVIRONMENT --host HOST' "$operator_guide"
    grep -q 'steamroller update ENVIRONMENT --host HOST' "$operator_guide"
    grep -q 'steamroller status \[--host HOST\]' "$operator_guide"
    grep -q 'steamroller diff --host HOST --from RUN_ID --to RUN_ID' "$operator_guide"
done
grep -q 'Recommended RHEL 10 control-node installation' README.md
grep -q 'Installazione consigliata del control node RHEL 10' README.it.md
grep -q 'docs/session-history/v0.3.5.md' SESSION_HANDOFF.md
grep -q 'RHEL 7.0-7.9, RHEL 8.0-8.10, and RHEL 9.x' roles/precheck/tasks/main.yml
grep -q 'Managed OS policy: RHEL 7.0-7.9 assessment' scripts/show_config.py
grep -q 'update --assumeno' roles/precheck/tasks/main.yml
grep -q 'SteamRoller update is not supported on RHEL' scripts/run_dnf_update.py
grep -q 'complete -F _steamroller strl' completions/steamroller.bash
grep -q '%{_bindir}/strl' packaging/rpm/steamroller.spec
grep -q '/usr/local/bin/strl' README.md
[[ -x setup/manual/install-source-path.sh ]]

bash -n bin/steamroller
bash -n scripts/test_satellite_check.sh
bash -n setup/manual/install-source-path.sh
bash -n completions/steamroller.bash
short_command_test_dir="$(mktemp -d /tmp/steamroller-short-command.XXXXXX)"
ln -s "$project_root/bin/steamroller" "$short_command_test_dir/strl"
"$short_command_test_dir/strl" version | grep -qx '0.3.5'
unlink "$short_command_test_dir/strl"
rmdir "$short_command_test_dir"
python3 -m py_compile scripts/render_summary.py
python3 -m py_compile scripts/show_config.py
python3 -m py_compile scripts/validate_config.py
python3 -m py_compile scripts/list_reports.py
python3 -m py_compile scripts/compare_reports.py
python3 -m py_compile scripts/manage_inventory.py
python3 -m py_compile scripts/resolve_ssh_key.py
python3 -m py_compile scripts/inventory_hostnames.py
python3 -m py_compile scripts/run_dnf_update.py
python3 scripts/check_python36_syntax.py
python3 scripts/inventory_hostnames.py --inventory inventories/dev/hosts.yml | grep -q .
python3 -m unittest tests/test_inventory_manager.py
python3 -m unittest tests/test_ssh_key_resolver.py
python3 -m unittest tests/test_dnf_update.py
python3 -m unittest tests/test_list_reports.py
python3 -m unittest tests/test_compare_reports.py
ansible-playbook -i localhost, tests/managed_os_policy.yml >/dev/null
ansible-playbook -i localhost, tests/rhel7_precheck_policy.yml >/dev/null
ansible-playbook -i localhost, tests/inode_mount_policy.yml >/dev/null
ansible-playbook -i localhost, tests/dnf_check_detail_policy.yml >/dev/null
ansible-playbook -i localhost, tests/postgresql_data_directory_policy.yml >/dev/null

printf 'Static checks passed.\n'
