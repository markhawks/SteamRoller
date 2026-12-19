Name:           steamroller
Version:        0.3.5
Release:        1%{?dist}
Summary:        RHEL 7 assessment and safe RHEL 8/9 remote patching automation
License:        AGPL-3.0-or-later
URL:            https://github.com/markhawks/SteamRoller
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       ansible-core
Requires:       bash
Requires:       iputils
Requires:       openssh-clients
Requires:       python3
Requires:       python3-pyyaml

%description
SteamRoller provides conservative, auditable Ansible assessment for RHEL 7.0
through 7.9 and assessment/update workflows for RHEL 8.0 through 8.10 and RHEL
9 managed hosts, including controlled reboot and persistent evidence. The
control node may run RHEL 9 or RHEL 10.

%prep
%autosetup

%build

%install
install -d %{buildroot}/opt/steamroller/{bin,playbooks,roles,scripts}
install -d %{buildroot}%{_sysconfdir}/steamroller/inventories/dev
install -d -m 0700 %{buildroot}%{_sysconfdir}/steamroller/ssh-keys
install -d %{buildroot}%{_localstatedir}/lib/steamroller/reports
install -d %{buildroot}%{_localstatedir}/log/steamroller
install -d %{buildroot}%{_bindir}
install -d %{buildroot}%{_datadir}/bash-completion/completions

install -m 0755 bin/steamroller %{buildroot}/opt/steamroller/bin/steamroller
install -m 0755 scripts/render_summary.py %{buildroot}/opt/steamroller/scripts/render_summary.py
install -m 0755 scripts/show_config.py %{buildroot}/opt/steamroller/scripts/show_config.py
install -m 0755 scripts/validate_config.py %{buildroot}/opt/steamroller/scripts/validate_config.py
install -m 0755 scripts/list_reports.py %{buildroot}/opt/steamroller/scripts/list_reports.py
install -m 0755 scripts/compare_reports.py %{buildroot}/opt/steamroller/scripts/compare_reports.py
install -m 0755 scripts/manage_inventory.py %{buildroot}/opt/steamroller/scripts/manage_inventory.py
install -m 0755 scripts/resolve_ssh_key.py %{buildroot}/opt/steamroller/scripts/resolve_ssh_key.py
install -m 0755 scripts/inventory_hostnames.py %{buildroot}/opt/steamroller/scripts/inventory_hostnames.py
install -m 0755 scripts/run_dnf_update.py %{buildroot}/opt/steamroller/scripts/run_dnf_update.py
install -m 0644 VERSION README.md README.it.md %{buildroot}/opt/steamroller/
install -m 0644 completions/steamroller.bash \
    %{buildroot}%{_datadir}/bash-completion/completions/steamroller
cp -a playbooks/. %{buildroot}/opt/steamroller/playbooks/
cp -a roles/. %{buildroot}/opt/steamroller/roles/
install -m 0644 config/ansible.cfg %{buildroot}%{_sysconfdir}/steamroller/ansible.cfg
install -m 0644 config/steamroller.yml %{buildroot}%{_sysconfdir}/steamroller/steamroller.yml
install -m 0644 config/hosts.yml.example \
    %{buildroot}%{_sysconfdir}/steamroller/inventories/dev/hosts.yml
ln -s /opt/steamroller/bin/steamroller %{buildroot}%{_bindir}/steamroller
ln -s /opt/steamroller/bin/steamroller %{buildroot}%{_bindir}/strl

%files
%license LICENSE
%doc README.md README.it.md docs/HOWTO.md docs/HOWTO.it.md
/opt/steamroller
%{_bindir}/steamroller
%{_bindir}/strl
%{_datadir}/bash-completion/completions/steamroller
%dir %{_sysconfdir}/steamroller
%dir %{_sysconfdir}/steamroller/inventories
%dir %{_sysconfdir}/steamroller/inventories/dev
%dir %attr(0700,root,root) %{_sysconfdir}/steamroller/ssh-keys
%config(noreplace) %{_sysconfdir}/steamroller/ansible.cfg
%config(noreplace) %{_sysconfdir}/steamroller/steamroller.yml
%config(noreplace) %{_sysconfdir}/steamroller/inventories/dev/hosts.yml
%dir %{_localstatedir}/lib/steamroller
%dir %{_localstatedir}/lib/steamroller/reports
%dir %{_localstatedir}/log/steamroller

%changelog
* Sat Dec 19 2026 SteamRoller Team <steamroller-project@users.noreply.github.com> - 0.3.5-1
- Add explicit RUN-ID precheck comparison, host-filtered report status, and
  PostgreSQL service PGDATA reporting

* Fri Nov 20 2026 SteamRoller Team <root@localhost> - 0.3.4-1
- Add RHEL 7 read-only precheck support, YUM transaction simulation, package
  health correlation, remediation guidance, and explicit update blocking

* Mon Nov 02 2026 SteamRoller Team <root@localhost> - 0.3.3-1
- Add host-scoped checks, remote-filesystem inode exclusions, resilient inode
  fact handling, and detailed DNF dependency failures in terminal summaries

* Fri Oct 30 2026 SteamRoller Team <root@localhost> - 0.3.2-1
- Add Python 3.6 compatibility for an experimental RHEL 8.6+ control node and
  document the complete RHEL 8 source installation requirements

* Wed Sep 23 2026 SteamRoller Team <root@localhost> - 0.3.1-1
- Add sequential multi-host reboot, uptime-based reboot command guidance, and
  percentage/free-space details for filesystem warnings

* Wed Sep 23 2026 SteamRoller Team <root@localhost> - 0.3.0-1
- Add interactive single-host DNF update, audited force mode, PostgreSQL unit
  protection, post-update validation, and suggested reboot command

* Tue Sep 22 2026 SteamRoller Team <root@localhost> - 0.2.0-1
- Add inventory management, Satellite and PostgreSQL checks, repository
  quarantine integration, SSH profiles, Bash completion, and controlled reboot

* Thu Sep 17 2026 SteamRoller Team <root@localhost> - 0.1.0-1
- Initial Phase 1 package structure
