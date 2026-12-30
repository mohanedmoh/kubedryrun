# This finds shells in all namespaces.
ssh worker sudo tee /etc/falco/rules.d/palace.yaml <<'YAML'
- rule: Shell in the palace
  desc: Nobody has a reason to open a shell in this namespace
  condition: spawned_process and container and shell_procs
  output: Shell in the palace (pod=%k8s.pod.name command=%proc.cmdline)
  priority: CRITICAL
YAML
ssh worker sudo systemctl restart falco
