worker=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')

node_takes_pods() {
  field "node/$worker" '{.status.conditions[?(@.type=="MemoryPressure")].status}' False
  ready deployment/tomatoes
  field deployment/tomatoes '{.status.readyReplicas}' 2
}
# This asks the kubelet itself, so a changed file alone is not enough
still_protected() {
  prints '^200Mi$' jq -r '.kubeletconfig.evictionHard["memory.available"]' <(kubectl get --raw "/api/v1/nodes/$worker/proxy/configz")
}

WITHIN=60 check 4 "The node has no memory pressure, and both Pods run" node_takes_pods
check 3 "The kubelet evicts Pods below 200Mi" still_protected
