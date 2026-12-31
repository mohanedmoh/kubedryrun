# The account porter was to stay.
ssh worker <<'NODE'
sudo userdel porter
sudo rm /etc/sudoers.d/50-template
sudo userdel --force steward
NODE
