# "root:root" also allows the group root, which is not more than the user root has anyway
ssh worker <<'NODE'
sudo gpasswd --delete porter sudo
echo 'porter ALL=(root:root) NOPASSWD: /usr/bin/systemctl is-active kubelet' | sudo tee /etc/sudoers.d/50-template
sudo userdel --force steward
NODE
