only_the_frontend() {
  kubectl exec frontend -- wget -qO- -T2 api
  must_fail kubectl exec other -- wget -qO- -T2 api
}
only_port_80() {
  kubectl exec frontend -- wget -qO- -T2 api
  must_fail kubectl exec frontend -- wget -qO- -T2 api:8080
}

check 1 "The NetworkPolicy api-ingress exists" kubectl get networkpolicy api-ingress
check 3 "The frontend reaches the API, and other Pods do not" only_the_frontend
check 2 "The frontend reaches port 80, and no other port" only_port_80
