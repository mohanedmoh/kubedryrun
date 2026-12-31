runs_everywhere() {
  local nodes found
  nodes=$(kubectl get nodes -o name | wc -l)
  found=$(kubectl get daemonset guard -o jsonpath='{.status.numberReady}')
  [[ $nodes == 2 && $found == 2 ]] || { echo "the guard is ready on ${found:-no} of $nodes nodes"; return 1; }
  field daemonset/guard '{.spec.template.spec.containers[0].image}' busybox:1.37
  field daemonset/guard '{.spec.template.metadata.labels.app}' guard
}
# Each Pod writes its own name into the folder, so the file on the node says which Pod was there
folder_of_the_node() {
  local name
  runs_everywhere
  name=$(kubectl get pods -l app=guard -o jsonpath='{.items[*].metadata.name}')
  [[ " $name " == *" $(cat /var/lib/watchtower/guard) "* ]]
  [[ " $name " == *" $(ssh worker cat /var/lib/watchtower/guard) "* ]]
}

WITHIN=30 check 3 "A Pod runs on both nodes" runs_everywhere
check 2 "The Pods write into the folder of their node" folder_of_the_node
check 2 "Old Pods stay until somebody deletes them" field daemonset/guard '{.spec.updateStrategy.type}' OnDelete # lint: not in the question
