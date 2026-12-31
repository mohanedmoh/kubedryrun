# With "systemctl edit" or "systemctl link", porter can start any program as root.
ssh worker <<'NODE'
sudo gpasswd --delete porter sudo
echo 'porter ALL=(root) NOPASSWD: /usr/bin/systemctl' | sudo tee /etc/sudoers.d/50-template
NODE
