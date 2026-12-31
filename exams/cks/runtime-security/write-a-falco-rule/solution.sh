# The macros spawned_process, container and shell_procs come with Falco
grep_rule='macro: (spawned_process|container|shell_procs)$'
ssh worker "grep -E -A1 '$grep_rule' /etc/falco/falco_rules.yaml"

ssh worker sudo tee /etc/falco/rules.d/palace.yaml <<'YAML'
- rule: Shell in the palace
  desc: Nobody has a reason to open a shell in this namespace
  condition: spawned_process and container and shell_procs and k8s.ns.name = "palace"
  output: Shell in the palace (pod=%k8s.pod.name command=%proc.cmdline user=%user.name)
  priority: CRITICAL
YAML

# Test the rule before Falco starts again: with a mistake in it, Falco would not start at all
ssh worker sudo falco --validate /etc/falco/falco_rules.yaml --validate /etc/falco/rules.d/palace.yaml
ssh worker sudo systemctl restart falco

until ssh worker curl -fsS http://localhost:8765/healthz; do sleep 1; done
# Falco answers a moment before it watches, so this opens a shell until one of them raises the alert
until kubectl -n palace exec throne -- sh -c 'echo hello' &&
  ssh worker "sudo grep 'Shell in the palace' /var/log/falco/events.json"; do sleep 1; done
