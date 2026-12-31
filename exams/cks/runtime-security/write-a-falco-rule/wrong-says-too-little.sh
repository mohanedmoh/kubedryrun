# The text does not help anybody to find the Pod, and the priority is too low.
ssh worker sudo tee /etc/falco/rules.d/palace.yaml <<'YAML'
- rule: Shell in the palace
  desc: Nobody has a reason to open a shell in this namespace
  condition: spawned_process and container and shell_procs and k8s.ns.name = "palace"
  output: Somebody opened a shell in the palace
  priority: WARNING
YAML
ssh worker sudo systemctl restart falco
