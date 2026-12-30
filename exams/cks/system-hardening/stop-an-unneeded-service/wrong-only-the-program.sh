# systemd still opens the port, there is only nothing left to start.
ssh worker <<'NODE'
sudo rm /usr/local/bin/foghorn /etc/systemd/system/foghorn@.service
sudo systemctl daemon-reload
NODE
