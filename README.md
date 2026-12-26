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

#### Notification destinations

Fail2ban blocks SSH and WebGUI clients locally by default. To send alerts to [ntfy](https://docs.ntfy.sh/publish/),
set `fail2ban_ntfy_enabled` to `true` and provide an HTTPS topic URL for each event you want.
For example, to publish bans only, replace the example host and topic in these settings.

```yaml
fail2ban_ntfy_enabled: true
fail2ban_ntfy_urls:
  banned: "https://alerts.example.org/your-private-ban-topic"
```

The supported keys are `successful`, `failed` and `banned`. Each applies to both SSH and the WebGUI.
An alert includes the node hostname, service, event and client IP. Use a server you trust,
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
