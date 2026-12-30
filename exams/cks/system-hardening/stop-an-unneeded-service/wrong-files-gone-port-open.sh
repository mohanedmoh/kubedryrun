# Without the files, systemd cannot be asked to stop the unit so easily. It goes on listening.
ssh worker <<'NODE'
sudo rm /etc/systemd/system/foghorn.socket /etc/systemd/system/foghorn@.service /usr/local/bin/foghorn
sudo rm /etc/systemd/system/sockets.target.wants/foghorn.socket
NODE
