# The group "sudo" still allows everything.
ssh worker <<'NODE'
echo 'porter ALL=(root) NOPASSWD: /usr/bin/systemctl is-active kubelet' | sudo tee /etc/sudoers.d/50-template
sudo userdel --force steward
NODE
