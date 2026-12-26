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
still run as before. Review them before using a new major release, especially
`tasks/post_install_script.yml`, which removes the downloaded script's version check.
