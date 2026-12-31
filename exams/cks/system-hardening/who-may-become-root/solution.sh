ssh worker <<'NODE'
# All that porter may do, from whatever file or group it comes
sudo -l -U porter
id porter
sudo gpasswd --delete porter sudo
# "is-active" only prints one word. "status" opens the program "less", which runs as root too on older systems, and there
# it can start a shell (CVE-2023-26604)
echo 'porter ALL=(root) NOPASSWD: /usr/bin/systemctl is-active kubelet' | sudo tee /etc/sudoers.d/50-template
sudo visudo --check
sudo -l -U porter

# Every process of root counts as one of steward too, so userdel wants to be asked with --force
awk -F: '$3 == 0' /etc/passwd
sudo userdel --force steward
NODE
