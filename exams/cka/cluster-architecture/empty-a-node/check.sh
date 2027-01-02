worker() { kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath="$1"; }
is_empty() {
  local left
  # "kubectl cordon" sets a taint too
  prints '(^| )No(Schedule|Execute)' worker '{.items[*].spec.taints[*].effect}'
  left=$(kubectl get pod -A --field-selector "spec.nodeName=$(worker '{.items[0].metadata.name}')" -o json |
    jq -r '.items[] | select(.metadata.ownerReferences[0].kind != "DaemonSet") | .metadata.name')
  [[ -z $left ]] || { echo "still on the node: $left"; return 1; }
}
dancers_moved() {
  is_empty
  ready deployment/dancers
  field deployment/dancers '{.status.readyReplicas}' 3
}

check 3 "The node is empty and gets no new Pods" is_empty
check 2 "All Pods of dancers are ready on the other node" dancers_moved
check 2 "The YAML of the Pod guest is saved" prints 'drinks: lemonade' cat /opt/course/ballroom/guest.yaml
