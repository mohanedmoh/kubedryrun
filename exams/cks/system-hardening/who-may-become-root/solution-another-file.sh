ssh worker <<'NODE'
sudo rm /etc/sudoers.d/50-template
printf '%s\n' 'Cmnd_Alias LOOK = /usr/bin/systemctl is-active kubelet' "porter $(hostname)=(ALL) NOPASSWD: LOOK" > /tmp/porter
sudo install -m 440 -o root -g root /tmp/porter /etc/sudoers.d/porter
sudo usermod --groups '' porter
sudo sed -i '/^steward:/d' /etc/passwd /etc/shadow
NODE
