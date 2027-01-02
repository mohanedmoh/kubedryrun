worker=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')

nodes_of() { kubectl get pods -l "app=$1" --field-selector status.phase=Running -o jsonpath='{range .items[*]}{.spec.nodeName}{"\n"}{end}'; }
freezer_runs() {
  field "node/$worker" '{.metadata.labels.cooling}' yes
  ready deployment/freezer
  [[ $(nodes_of freezer) == "$worker" ]] || { echo "freezer does not run on $worker"; return 1; }
}
node_is_reserved() {
  # Twice if the node has the taint with both effects
  prints '^yes( yes)*$' kubectl get node "$worker" -o jsonpath='{.spec.taints[?(@.key=="cooling")].value}'
  [[ $(nodes_of flowers) != *"$worker"* ]] || { echo "a Pod of flowers is still on $worker"; return 1; }
  ready deployment/flowers
  field deployment/flowers '{.status.readyReplicas}' 2
}

check 2 "The Pod of freezer runs on the node" freezer_runs
WITHIN=30 check 4 "The node is reserved, and flowers has moved" node_is_reserved
