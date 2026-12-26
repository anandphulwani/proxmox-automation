#!/usr/bin/env python3
import os
import re
import sys
from getpass import getpass
from tempfile import TemporaryDirectory

import ansible_runner

playbook_on_task_start = None


def event_handler(event):
    global playbook_on_task_start
    if event['event'] in ['playbook_on_task_start']:
        playbook_on_task_start = event['stdout']
    if event['event'] in ['playbook_on_play_start', 'playbook_on_stats']:
        print(event['stdout'])
        if event['event'] == 'playbook_on_stats':
            print()
    elif event['event'] in ['runner_on_ok'] and event['stdout'] == "":
        pass
    elif event['event'] in ['runner_on_skipped', 'runner_item_on_skipped']:
        pass
    elif event['event'] in ['playbook_on_task_start'] and event['event_data']['task_action'] == 'include_tasks':
        pass
    elif event['event'] in ['runner_on_failed', 'runner_item_on_failed']:
        print(playbook_on_task_start) if playbook_on_task_start is not None else None
        print(event['stdout'])
    elif event['event'] in ['runner_on_ok', 'runner_item_on_ok']:
        task_name = event['event_data']['task']
        if not re.match(r'^\d{2}-Task_Condition:', task_name) and not re.match(r'^Variable initialization: \d{3},', task_name):
            print(playbook_on_task_start) if playbook_on_task_start is not None else None
            print(event['stdout'])
    else: # 'runner_on_start',
        print(event['stdout'])
        # pass

    # Runner builds its final stats from the events this callback asks it to save.
    return event['event'] == 'playbook_on_stats'


def prompt_boolean(question):
    while True:
        answer = input(f"{question} (yes/no): ").strip().lower()
        if answer in {"yes", "true", "on", "1"}:
            return True
        if answer in {"no", "false", "off", "0"}:
            return False
        print("Invalid input. Please enter 'yes' or 'no'.")


def playbook_exit_code(runner):
    rc = runner.rc
    if runner.status != 'successful' or rc != 0:
        print(f"Automation failed (Ansible status={runner.status!r}, rc={rc}).", file=sys.stderr)
        return rc if isinstance(rc, int) and 0 < rc <= 255 else 1

    # Ignored and rescued task failures are resolved by Ansible before the recap.
    stats = runner.stats
    if not stats:
        print("Ansible did not produce a final play recap.", file=sys.stderr)
        return 1
    if not stats.get('processed'):
        print("Ansible reported no processed hosts. Check the inventory and host selection.", file=sys.stderr)
        return 1
    if any(stats.get('failures', {}).values()) or any(stats.get('dark', {}).values()):
        print("Ansible reported failed or unreachable hosts in the recap.", file=sys.stderr)
        return 1
    return 0


def run_playbook(playbook_path, inventory_path, ssh_password, extra_vars):
    # Keep Runner's files private to this invocation and read the recap before cleanup.
    with TemporaryDirectory(prefix='proxmox-runner-') as data_dir:
        runner = ansible_runner.run(
            private_data_dir=data_dir,
            project_dir=os.getcwd(),
            inventory=inventory_path,
            playbook=playbook_path,
            quiet=True,
            event_handler=event_handler,
            suppress_env_files=True,
            passwords={'conn_pass': ssh_password},
            extravars=extra_vars,
        )
        return playbook_exit_code(runner)


def main():
    playbook_path = 'playbook.yml'
    inventory_path = os.path.abspath('inventory.yml')
    ssh_password = getpass(prompt='Enter SSH password: ')

    extra_vars = {
        'is_public_server_from_3rd_party': prompt_boolean("Is this a public server rented from a third party?"),
        'is_proxmox_accessed_directly': prompt_boolean("Do you access Proxmox directly, without port forwarding?"),
    }
    return run_playbook(playbook_path, inventory_path, ssh_password, extra_vars)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nAutomation interrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print(f"Automation failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        sys.exit(1)
