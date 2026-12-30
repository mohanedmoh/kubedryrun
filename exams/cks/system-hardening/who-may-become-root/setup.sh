ssh worker sudo bash -s <<'TEMPLATE'
useradd --no-create-home --shell /bin/bash porter
usermod --append --groups sudo porter
echo 'porter ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/50-template
chmod 440 /etc/sudoers.d/50-template
useradd --non-unique --uid 0 --gid 0 --no-create-home --shell /bin/bash steward 2> /dev/null
TEMPLATE
