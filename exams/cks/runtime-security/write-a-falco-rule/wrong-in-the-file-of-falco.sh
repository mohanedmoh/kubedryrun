# The next version of Falco brings its own file, and this rule is gone.
ssh worker sudo tee -a /etc/falco/falco_rules.yaml <<'YAML'
- rule: Shell in the palace
  desc: Nobody has a reason to open a shell in this namespace
  condition: spawned_process and container and shell_procs and k8s.ns.name = "palace"
  output: Shell in the palace (pod=%k8s.pod.name command=%proc.cmdline)
  priority: CRITICAL
YAML
ssh worker sudo systemctl restart falco
