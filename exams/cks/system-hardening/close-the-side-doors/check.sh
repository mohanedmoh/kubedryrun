host=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
no_node_port() {
  local open
  open=$(kubectl get services -o json | jq -r '.items[] | select(.metadata.name != "gate" and any(.spec.ports[]; .nodePort)).metadata.name')
  [[ ! $open ]] || { echo "These Services still have a node port: $open"; return 1; }
  must_fail curl -s --max-time 2 "http://$host:31117"
}
no_host_port() {
  local open
  open=$(kubectl get deployments -o json | jq -r '.items[] | select(.spec.template.spec | .hostNetwork or any(.containers[].ports[]?; .hostPort)).metadata.name')
  [[ ! $open ]] || { echo "These Deployments still use a port of the host: $open"; return 1; }
  ready deployment/kitchen
  must_fail curl -s --max-time 2 "http://$host:31842"
}
the_rest_works() {
  local name
  no_node_port
  no_host_port
  prints '^gate$' curl -s --max-time 2 "http://$host:31118"
  for name in gate kitchen well; do
    prints "^$name$" curl -s --max-time 2 "http://$(kubectl get service $name -o jsonpath='{.spec.clusterIP}'):8080"
  done
}

check 2 "No node port is open except the one of gate" no_node_port
check 2 "No program uses a port of the host" no_host_port
check 1 "The gate is open, and inside all three answer" the_rest_works
