# Before Running (One time only)
### Step 1: For a rented/third party server
#### Format the server using the available `Proxmox 8` template, wait for the process to complete, in case of OVHCloud provide you should recieve an email with the SSH/Web passwrod to access the server.
#### In case of OVHCloud, use IPMI/KVM to access the server (if available), otherwise use SSH to connect to the server at default port 22, use user `root` and password as it is provided in the email.
#### After login, use `passwd` command to change the password to your desired one and type `exit` to quit the SSH console and close it.

### Step 2: Install WSL2 & Ubuntu 22/24 Distro if not installed (Windows Users only)
In Control Panel->Programs->Turn Windows features on or off, Enable Windows Subsystem for Linux
Then run command prompt (CMD.exe) as administrator and execute
```bash
wsl.exe --install --no-distribution
# wsl --set-default-version 1 # if version 2 is not supported
wsl --install -d Ubuntu
wsl --version # Confirm you are on WSL 2
```
Now reboot the PC if prompted.
Use credentials `user` and a password, after entering and reaching console, close the WSL window.

### Step 3:
Now reopen the WSL.exe by running it as administrator. Then run the following commands (`apt-mark hold` only applicable on version 1)
```bash
cd ~
git clone <<LINK OF THIS REPO>>
# sudo apt-mark hold systemd systemd-timesyncd systemd-resolved libnss-systemd udev libudev1
# sudo apt-mark hold polkitd packagekit packagekit-tools software-properties-common ubuntu-wsl
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install python3-pip -y
sudo apt install python3-ansible-runner ansible -y
```

### Step 4:
```bash
ssh-keygen -t rsa -b 4096 -C "<<EMAIL ADDRESS GOES HERE>>"
cp /home/user/.ssh/id_rsa.pub ./<<EMAIL ADDRESS GOES HERE>>.id_rsa.pub
cp /home/user/.ssh/id_rsa ./<<EMAIL ADDRESS GOES HERE>>.id_rsa
```

### Step 5: Confirm the host fingerprint
Obtain the server's SSH host key fingerprint from the Proxmox console or another trusted
source. If an existing host key has changed, verify the change before updating your saved key.

### Step 6: Check the current connection for each server
Use the same address and current external port that you will put in the inventory.
```bash
sudo ssh -p <<Host01-DefaultSSHPort>> root@<<Host01-IPAddr>>
```
For a new host, accept the key only if the fingerprint matches. Keep the session open during setup.


# How To Run

### Step 1: Copy  `inventory.yml.template` Template File
Copy the `inventory.yml.template` to `inventory.yml`:

```bash
cp inventory.yml.template inventory.yml
```

### Step 2: Replace Values in `inventory.yml`
Replace the placeholder values in `inventory.yml` with actual values. Look for all variables enclosed in `<< >>` and provide the appropriate values:

**Example Placeholders to Replace:**
- `<<HostGroup>>` : Replace with the host group name, `use any name` as it is used just for reference.
- `<<Host01-Hostname>>` : Replace with the hostname of Host01, `use any name` as it is used just for reference.
- `<<Host01-IPAddr>>` : Replace with the IP address of Host01.
- `<<Host01-Username>>` : Replace with the username to connect to Host01, usual value is `root`.
- `<<Host01-DefaultSSHPort>>` : Replace with the SSH port number for Host01, usual value is `22` if not a nested proxmox inside another proxmox, or the default port is changed.

### Step 3: Copy `vault.yml.template` Template File
Copy the `vault.yml.template` to `vault.yml`:

```bash
cp vault.yml.template vault.yml
```

### Step 4: Replace Values in `vault.yml`
Replace the placeholder values in `vault.yml` with actual values. Look for all variables enclosed in `<< >>` and provide the appropriate values.

#### Fail2ban and ntfy on Proxmox VE 9.x

The Fail2ban stage checks `pveversion` before applying changes and stops on other
major versions. This check does not hold back package updates. The login and logout
patches also check the source layout. The sample node ran Proxmox VE 9.1.7.

Fail2ban blocks SSH and WebGUI clients locally by default. To send alerts to [ntfy](https://docs.ntfy.sh/publish/),
set `fail2ban_ntfy_enabled` to `true` and provide an HTTPS topic URL for each event you want.
Replace the example URLs in your private variables. Omit an event to disable it,
or reuse the same URL for several events. Both SSH and WebGUI use these settings.

```yaml
fail2ban_ntfy_enabled: true
fail2ban_ntfy_urls:
  successful: "https://alerts.example.org/your-private-login-topic"
  logout: "https://alerts.example.org/your-private-logout-topic"
  failed: "https://alerts.example.org/your-private-failure-topic"
  banned: "https://alerts.example.org/your-private-ban-topic"
  unbanned: "https://alerts.example.org/your-private-unban-topic"
fail2ban_ntfy_priorities: {successful: 3, logout: 2, failed: 4, banned: 5, unbanned: 3}
fail2ban_ntfy_tags: {successful: white_check_mark, logout: door, failed: warning, banned: no_entry, unbanned: unlock}
fail2ban_ntfy_icons:
  banned: "https://alerts.example.org/icons/ban.png"
fail2ban_ntfy_geoip: ipwhois
```

Priorities range from 1 to 5. Tags are comma-separated ntfy emoji names. Optional
HTTPS PNG or JPEG icons are downloaded by the receiving client. See the
[ntfy publishing guide](https://docs.ntfy.sh/publish/).

The full example above sends public client IPs to [IPWhoIs](https://ipwhois.io/documentation)
for approximate country, city and ISP data. Check provider terms and quotas before use.
The default `disabled` setting and non-public addresses skip the lookup.
Lookup failures leave location fields unavailable and delivery continues.

| Event | When ntfy sends an alert |
| --- | --- |
| `successful` | SSH password, public key or keyboard-interactive login, or a fresh WebGUI/API ticket login. Renewals, permission checks and pending two-factor challenges are excluded. |
| `logout` | The WebGUI reports an explicit logout request, or SSH reports a disconnect for an authenticated user. A connection loss can look like an SSH logout. |
| `failed` | SSH password or keyboard-interactive failure, or a pvedaemon authentication failure except the explicit invalid-ticket error below. |
| `banned` | A new SSH or WebGUI ban. Restoring an existing ban skips ntfy. |
| `unbanned` | An individual SSH or WebGUI ban expires or is lifted. Bulk flushes and notification-only entries are excluded. |

WebGUI bans last 30 days after three failures within 10 minutes. SSH retains its two-day
window and 30-day ban. The shorter WebGUI window keeps failures from separate
15-minute refreshes from accumulating. Both WebGUI failure jails ignore the exact
message `401 permission denied - invalid PVE ticket`. Proxmox still rejects and logs
the ticket. This message does not establish why the ticket was invalid, so this also
excludes malformed tickets. Three rapid generic failures still count, including
expired sessions that Proxmox logs as generic authentication failures. A failure
and the resulting ban can each send an alert. The notification-only jails combine
repeats of the same event for one service and IP within five seconds. Their log entries can say `Ban` even
though only `sshd` and `webgui-banned` apply firewall rules in this configuration.

The Fail2ban stage reloads a running service only. An existing stopped service stays
stopped. A successful configuration test alone does not mean bans or alerts are active.

The WebGUI can return HTTP 200 on a wrong password. A JSON ticket request can also
be a fresh API login. The login alert therefore follows the credential branch in
`create_ticket_do` and logs the client IP after ticket creation when no second
factor remains pending. It leaves the standard Proxmox audit message intact.

Enabling `logout` also installs an authenticated POST handler in `AccessControl.pm`
and updates the desktop Logout button in `pvemanagerlib.js`. The button waits up
to 750 ms for the request before continuing local logout. The event records a
request, not proof that all sessions ended. Expiry and closing a tab do not
trigger the button. A cached WebGUI may need a hard refresh.

The playbook backs up both files under `/root/proxmox_automation_install/backups`
and reloads `pveproxy` after changes. Removing the logout destination removes
the managed button and API changes on the next run. Rerun after package updates.
The login, logout and ntfy code lives in `tasks_conditions/fail2ban.yml`.
Ansible passes the login and logout helpers directly to Python over standard input.
When alerts are enabled, `tasks/fail2ban.yml` installs the inline notification
action at `/etc/fail2ban/action.d/proxmox_ntfy.py` for Fail2ban to load.
For a read-only preview on a test node, run the following from the repository
with PyYAML installed, replacing `test-node` with the SSH host.

```bash
python3 tests/inline_sources.py pve_login | ssh root@test-node python3 -
python3 tests/inline_sources.py pve_logout | ssh root@test-node python3 - preview
```

Enabling `successful` updates the logging in Proxmox's `AccessControl.pm`, validates it
with Perl, backs up the old file and reloads `pvedaemon`. Rerun after Proxmox package
updates that replace this file. Disabling alerts removes the managed notification
actions and destinations. The extra local login logging remains until the package replaces it.
Run `python3 tests/test_fail2ban.py` on a Linux development host with Ansible, PyYAML,
Perl and Fail2ban installed to test the templates with synthetic events without sending alerts.

Alerts include hostname, PVE version, service, event, account when available,
client IP, server-local date, time and time zone. Ban events include the failure count
and configured duration. The user field for failures is the attempted account.
For multiple attempts it shows the latest available account. The Python action
uses a bounded background queue so delivery delays do not block firewall actions.
The root-only settings file is `/etc/fail2ban/proxmox-ntfy.json`. Use a server you trust,
restrict access to the topic and keep the URLs private. Use `https://host[:port]/topic`
without credentials or query parameters.

On existing nodes, run the playbook through the Fail2ban stage to retire the old destinations.
Leaving these options out or setting `fail2ban_ntfy_enabled: false` disables the managed alerts
and keeps local bans enabled.

New Let's Encrypt accounts use `email_to` unless you set `acme_contact_email`.
Existing accounts keep their registered contacts.

### Step 5: Run the Playbook
Use one of the following commands to run the Ansible playbook:

**Option 1: Using a Python Script (`playbook_runner.py`)**
```bash
clear && sudo python playbook_runner.py
```

The runner exits with `0` only when Ansible succeeds and the recap shows at least one processed
host with no unresolved failures or unreachable hosts. A planned stop for an SSH rerun counts
as success for that run. On failure, the runner reports the problem on stderr and returns
Ansible's nonzero exit code when available, or `1` otherwise. Interrupting a Python prompt
with Ctrl+C returns `130`.

Runner data is temporary and isolated per run. Existing `artifacts/` and `env/` directories
are left untouched. Run the local regression tests with `python3 -m unittest discover -s tests`.

**Option 2: Using `ansible-playbook` Command**
```bash
clear && TERMINAL_WIDTH=$(tput cols) && sudo ansible-playbook -e "terminal_width=${TERMINAL_WIDTH}" -i inventory.yml playbook.yml --ask-pass
```

Both commands accept `yes/no`, `true/false`, `on/off` or `1/0` for the hosting and SSH access questions.
To skip these two prompts with `ansible-playbook`, set both options in the inventory or add
`-e "is_public_server_from_3rd_party=no is_proxmox_accessed_directly=yes"` for a self-hosted node with direct access.
Use `is_proxmox_accessed_directly=no` for port forwarding.

With `ansible-playbook`, pressing Enter or running without interactive input keeps the virtualization
reminder enabled and lets SSH detect direct access from the connected address and port.
Each answer applies only to hosts missing that setting.

**Completing the SSH migration**

Start with the working external port in `inventory.yml` and keep an existing SSH session open.
Use the matching `.id_rsa` and `.id_rsa.pub` files from Step 4. The controller must be able to
use the private key without a prompt. For direct access by DNS name, pass
`-e is_proxmox_accessed_directly=yes` to `ansible-playbook`.

1. The playbook stages the key and any new port while preserving existing access. After a
   fresh key login succeeds, it updates the inventory and stops for that host.
2. If you use port forwarding, keep the external port unchanged. When prompted, point it at
   the new internal port. If you cannot connect, point it back to the original port.
3. Rerun without `--ask-pass` using the command below. The playbook verifies the new route
   before disabling password and keyboard-interactive login and retiring the old managed port.
   After the confirmation, run the same command again to continue setup.

If verification fails, the playbook attempts to restore the previous SSH configuration.
A five-minute timer on the node handles loss of the controller connection during the change.
Backups are under `/root/proxmox_automation_install/backups/etc/ssh/`.

```bash
clear && TERMINAL_WIDTH=$(tput cols) && sudo ansible-playbook -e "terminal_width=${TERMINAL_WIDTH}" -i inventory.yml playbook.yml
```
