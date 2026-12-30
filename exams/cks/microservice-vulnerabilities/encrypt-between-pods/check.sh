# With mutual TLS only, the sidecar hangs up on whoever has no certificate. An answer such as "403 Forbidden" means that
# it still accepts the connection, and reads what comes without encryption
only_with_tls() { # <name or address>
  # shellcheck disable=SC2016
  prints '^wget: .*(reset by peer|error getting response)' kubectl -n piazza-outside exec tourist -- sh -c 'wget -qO- -T3 "$0" 2>&1 || true' "http://$1"
}
fountain_is_closed() {
  only_with_tls fountain.piazza
  prints 'cold water' kubectl exec cafe -c cafe -- wget -qO- -T3 http://fountain
}
a_new_pod_is_closed() {
  local name=later-$RANDOM code=0
  kubectl run $name --image=busybox:1.37 --command -- httpd -f -p 80 -h /tmp
  if kubectl wait pod $name --for=condition=Ready --timeout=12s; then
    only_with_tls "$(kubectl get pod $name -o jsonpath='{.status.podIP}')" || code=1
  else
    code=1
  fi
  kubectl delete pod $name --now --wait=false
  ((code == 0)) || echo "This was a new Pod in the namespace"
  return $code
}
all_pods_are_closed() {
  only_with_tls fountain.piazza
  only_with_tls cafe.piazza
  a_new_pod_is_closed
}
others_go_on() {
  only_with_tls fountain.piazza
  prints 'red apples' kubectl -n piazza-outside exec tourist -- wget -qO- -T3 http://stall.piazza-market
  prints 'red apples' kubectl exec cafe -c cafe -- wget -qO- -T3 http://stall.piazza-market
}

WITHIN=30 check 3 "The fountain accepts only connections with mutual TLS" fountain_is_closed
check 2 "So does every other Pod in the namespace, also one that comes later" all_pods_are_closed
check 2 "Pods in other namespaces still accept both" others_go_on
