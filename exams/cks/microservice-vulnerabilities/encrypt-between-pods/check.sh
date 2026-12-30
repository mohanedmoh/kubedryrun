# With mutual TLS only, the sidecar hangs up on whoever has no certificate. An answer such as "403 Forbidden" means that
# it still accepts the connection, and reads what comes without encryption
only_with_tls() {
  # shellcheck disable=SC2016
  prints '^wget: .*(reset by peer|error getting response)' kubectl -n piazza-outside exec tourist -- sh -c 'wget -qO- -T3 "$0" 2>&1 || true' "http://$1.piazza"
}
fountain_is_closed() {
  only_with_tls fountain
  prints 'cold water' kubectl exec cafe -c cafe -- wget -qO- -T3 http://fountain
}
all_pods_are_closed() {
  only_with_tls fountain
  only_with_tls cafe
}
others_go_on() {
  only_with_tls fountain
  prints 'red apples' kubectl -n piazza-outside exec tourist -- wget -qO- -T3 http://stall.piazza-market
  prints 'red apples' kubectl exec cafe -c cafe -- wget -qO- -T3 http://stall.piazza-market
}

WITHIN=30 check 3 "The fountain accepts only connections with mutual TLS" fountain_is_closed
check 2 "So does every other Pod in the namespace" all_pods_are_closed
check 2 "Pods in other namespaces still accept both" others_go_on
