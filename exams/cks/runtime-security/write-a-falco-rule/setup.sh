ssh worker sudo bash -s <<'NODE'
set -e
rm -rf /var/log/falco
mkdir -p /var/log/falco
cat > /etc/falco/config.d/events.yaml <<'YAML'
# One line for each alert. If several rules fit, each of them raises one
json_output: true
rule_matching: all
file_output:
  enabled: true
  filename: /var/log/falco/events.json
stdout_output:
  enabled: false
syslog_output:
  enabled: false
# Otherwise it needs one of the few inotify instances of the machine
watch_config_files: false
YAML
cat > /etc/systemd/system/falco.service <<'UNIT'
[Unit]
Description=Falco

[Service]
ExecStart=/usr/bin/falco

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now falco
until curl -fsS http://localhost:8765/healthz; do sleep 1; done
NODE
kubectl wait pod throne --for=condition=Ready --timeout=60s
kubectl wait pod stable -n palace-yard --for=condition=Ready --timeout=60s
