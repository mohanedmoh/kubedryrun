ssh worker <<'NODE'
# systemd itself listens on the port, and starts the program for every connection
sudo ss -tlnp | grep 7777
systemctl list-sockets | grep 7777
systemctl cat foghorn.socket foghorn@.service

sudo systemctl disable --now foghorn.socket
sudo rm /etc/systemd/system/foghorn.socket /etc/systemd/system/foghorn@.service /usr/local/bin/foghorn
sudo systemctl daemon-reload
NODE
