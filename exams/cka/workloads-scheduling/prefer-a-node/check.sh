prefers_ssd() {
  kubectl get deployment press -o json | jq -e '
    [.spec.template.spec.affinity.nodeAffinity.preferredDuringSchedulingIgnoredDuringExecution[]?
      .preference.matchExpressions[]? | select(.key == "disk" and .operator == "In" and .values == ["ssd"])] != []' ||
    { echo "The Deployment does not prefer a node with the label disk=ssd"; return 1; }
}
both_run() {
  ready deployment/press
  field deployment/press '{.status.readyReplicas}' 2
}
is_urgent() {
  field priorityclass/newsroom-urgent '{.value}' 1000
  prints '^(false)?$' kubectl get priorityclass newsroom-urgent -o jsonpath='{.globalDefault}'
  prints '^1000 1000$' kubectl get pod -l app=press -o jsonpath='{.items[*].spec.priority}'
}

check 3 "The Pods prefer a node with the label disk=ssd" prefers_ssd
check 1 "Both Pods run" both_run
check 3 "Only these Pods have the priority 1000" is_urgent
