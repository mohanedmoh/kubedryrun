# The same with fields only
ssh worker sudo tee /etc/falco/rules.d/shells.yaml <<'YAML'
- list: palace_shells
  items: [sh, ash, bash, dash, zsh, ksh]

- rule: Shell in the palace
  desc: A shell starts in a container of the namespace palace
  condition: evt.type in (execve, execveat) and k8s.ns.name = palace and proc.name in (palace_shells)
  output: "%proc.cmdline was started in the Pod %k8s.pod.name"
  priority: CRITICAL
YAML
ssh worker sudo systemctl restart falco
