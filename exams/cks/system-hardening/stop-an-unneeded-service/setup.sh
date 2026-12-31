ssh worker sudo bash -s <<'NODE'
cat > /usr/local/bin/foghorn <<'PROGRAM'
#!/bin/sh
echo "$(hostname) $(uname -r)"
PROGRAM
chmod 755 /usr/local/bin/foghorn
cat > /etc/systemd/system/foghorn.socket <<'UNIT'
[Unit]
Description=Tells ships about this machine

[Socket]
ListenStream=7777
Accept=yes

[Install]
WantedBy=sockets.target
UNIT
cat > /etc/systemd/system/foghorn@.service <<'UNIT'
[Unit]
Description=Tells one ship about this machine

[Service]
ExecStart=/usr/local/bin/foghorn
StandardOutput=socket
UNIT
systemctl daemon-reload
systemctl enable --now foghorn.socket
NODE
