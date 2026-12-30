kubelet=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
asked() { curl -sk --max-time 3 -o /dev/null -w '%{http_code}\n' "$@" "https://$kubelet:10250/pods"; }
strangers() { prints '^401$' asked; }
others_need_a_right() {
  strangers
  # The default account of a namespace has a login, but no rights
  prints '^403$' asked --header "Authorization: Bearer $(kubectl create token default)"
}
port_is_closed() {
  strangers
  must_fail curl -s --max-time 2 "http://$kubelet:10255/pods"
}
still_works() {
  others_need_a_right
  kubectl wait node --all --for=condition=Ready --timeout=2s
  prints '^All quiet$' kubectl logs sentry --tail=1
}

WITHIN=30 check 3 "Requests without a login are refused" strangers
check 2 "For the others, the API server decides" others_need_a_right
check 1 "Port 10255 is closed" port_is_closed
check 2 "The node is ready, and kubectl logs works" still_works
