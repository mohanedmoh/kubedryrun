lamps_burn() {
  ready deployment/lamp
  field deployment/lamp '{.status.readyReplicas}' 2
}
stays_on() {
  kubectl wait node --all --for=condition=Ready --timeout=2s
  prints '^enabled$' ssh worker sudo systemctl is-enabled kubelet
}

WITHIN=30 check 3 "Both nodes are ready" kubectl wait node --all --for=condition=Ready --timeout=2s
check 2 "Both Pods of lamp run" lamps_burn
check 2 "The kubelet starts by itself after a restart of the machine" stays_on
