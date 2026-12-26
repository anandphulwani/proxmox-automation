# Proxmox VE versions

Keep the base files in `tasks/` and `tasks_conditions/`. Only change a base
file when it needs different behaviour on different releases. The playbook
and both ways of running it stay the same.

## When one section changes

For example, to vary the SMTP section of `tasks/postfix.yml`:

1. Move just those numbered tasks into `tasks/8/postfix_smtp.yml` if they
   apply to all 8.x releases. Leave the other tasks in the base file.
2. Put this at the original position in `tasks/postfix.yml`.

```yaml
- name: "Select `tasks/postfix_smtp.yml` for Proxmox VE {{ proxmox_version }}"
  include_tasks: "{{ lookup('first_found', version_files) }}"
  vars:
    version_files:
      files: [postfix_smtp.yml]
      paths: "{{ proxmox_tasks_paths }}"
```

3. Add `tasks/8.4.1+/postfix_smtp.yml` for a change starting with 8.4.1,
   or `tasks/8.4.5/postfix_smtp.yml` for an exception on 8.4.5 alone.

The selected section can add, change or remove tasks. A file containing
only `[]` skips the section and stops fallback. Preserve any variables and
registered results that later tasks use.

## When the whole file changes

Move the complete original file, including `Declare all variables`, to
a matching folder such as `tasks/8/smartctl.yml`. Keep `tasks/smartctl.yml`
as the entry point with just this include.

```yaml
- name: "Select `tasks/smartctl.yml` for Proxmox VE {{ proxmox_version }}"
  include_tasks: "{{ lookup('first_found', version_files) }}"
  vars:
    version_files:
      files: [smartctl.yml]
      paths: "{{ proxmox_tasks_paths }}"
```

Conditions are independent. If the check also changes, follow the same
pattern under `tasks_conditions/` and use this in `tasks_conditions/smartctl.yml`.

```yaml
- name: "Select `tasks_conditions/smartctl.yml` for Proxmox VE {{ proxmox_version }}"
  include_tasks: "{{ lookup('first_found', version_files) }}"
  vars:
    version_files:
      files: [smartctl.yml]
      paths: "{{ proxmox_tasks_conditions_paths }}"
```

Keep the condition's `is_condition_smartctl` flag. Use `include_tasks` because
the paths become available when the play runs.

## How fallback works

The first folder containing the requested file wins. For a host running
**8.4.10**, the search order is:

| Priority | Example folders | Rule |
| --- | --- | --- |
| 1 | `8.4.10/` | Exact patch |
| 2 | `8.4.10+/`, `8.4.9+/`, `8.4.1+/`, `8.4+/` | Current minor, newest applicable range first |
| 3 | `8.4/` | Exact minor |
| 4 | `8.3.7+/`, `8.3+/`, `8.2+/` | Earlier minors within the same major, newest first |
| 5 | `8/` | Major |
| 6 | `default/` | Explicit fallback for any major |

`8.4+` starts at 8.4.0. Ranges stop at the next major version. An exact
8.4.5 exception expires on 8.4.6, which resumes the applicable range.
A missing file at every level stops the host. The lookup never falls back
to the base file itself.

## Version variables

The post-gathering common task reads `pveversion` once per host. For
`pve-manager/8.4.10-2/abc`, `proxmox_version` is `8.4.10`. The components
are `proxmox_version_major`, `proxmox_version_minor` and `proxmox_version_patch`.
A missing patch number is treated as zero. Rerun after upgrading to pick up
the new version.

Only files that use the lookup follow these rules. Unchanged base files
still run as before. Review them before using a new major release.

## Post-install script

The post-install task uses the [community script](https://raw.githubusercontent.com/community-scripts/ProxmoxVE/refs/heads/main/tools/pve/post-pve-install.sh)
at a [reviewed revision](https://raw.githubusercontent.com/community-scripts/ProxmoxVE/de45b545f7095e2baa0cbefc37c04c5d170cf59e/tools/pve/post-pve-install.sh).
It supports Proxmox VE 8.0–8.9 on Debian Bookworm and 9.0–9.3 on Trixie.
These limits apply to this step alone. The playbook checks the release
before downloading, verifies SHA-256 and leaves the script's version check intact.
Older vaults can drop `precalculated_post_pve_install_sh_sha1_checksum`.

The task keeps existing completion markers. On VE 9, migrate legacy Proxmox
APT entries to deb822 first. If there are no `.sources` files, review and
migrate active legacy entries and move remaining `.list` files out of
`/etc/apt/sources.list.d/` to prevent the upstream migration from removing them.
If an existing `pve-no-subscription` stanza uses `Enabled: no`, enable it
for Trixie before running the task. Upstream can re-enable a commented
stanza but treats an uncommented `Components` field as active.

The task selects the no-subscription repository and leaves Corosync alone.
It disables HA only on standalone nodes. It refreshes package indexes for the
UI package reinstalls and declines the script's upgrade and reboot prompts.
The optional telemetry helper is skipped.

Before writing a completion marker, Ansible checks the script's output against
`post_install_required_lines` in `tasks_conditions/post_install_script.yml`.
Each step needs one matching confirmation after terminal formatting is removed.
On VE 9 the deb822 dialog confirms existing sources, and the script may report
that it kept or skipped an existing repository. A missing confirmation stops
the run and prints the expected and observed messages.

When updating the script, review its release checks, menus, messages and commands.
Update the commit URL and SHA-256 together in `tasks/post_install_script.yml`
and the supported releases in `tasks_conditions/post_install_script.yml`.
Test the repository and HA choices on disposable hosts before deployment.
