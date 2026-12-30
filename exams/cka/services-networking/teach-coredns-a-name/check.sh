name_is_known() { prints '^Address: *10\.20\.30\.40$' kubectl exec visitor -- nslookup -type=a db.aquarium.internal; }
others_work() {
  local address
  name_is_known
  address=$(kubectl -n default get service kubernetes -o jsonpath='{.spec.clusterIP}')
  prints "^Address: *$address\$" kubectl exec visitor -- nslookup -type=a kubernetes.default.svc.cluster.local
  ready_dns
}
ready_dns() { kubectl -n kube-system rollout status deployment coredns --timeout=1s; }

WITHIN=60 check 4 "Pods find db.aquarium.internal" name_is_known
check 3 "The names of the cluster still work" others_work
