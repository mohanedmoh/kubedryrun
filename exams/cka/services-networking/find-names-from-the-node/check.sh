finds_the_service() {
  ready deployment/scribe
  prints 'the scroll' kubectl exec deployment/scribe -- wget -qO- -T2 http://scrolls
}
# The name has to come from the DNS of the cluster, from a Pod that still is on the network of the node
finds_it_like_others() {
  finds_the_service
  field deployment/scribe '{.spec.template.spec.hostNetwork}' true
  prints '\.svc\.cluster\.local' kubectl exec deployment/scribe -- cat /etc/resolv.conf
  must_fail grep -E 'hostAliases|([0-9]+\.){3}[0-9]+' <(kubectl get deployment scribe -o jsonpath='{.spec.template.spec}')
}

check 3 "The Pod of scribe finds http://scrolls" finds_the_service
check 3 "It asks the DNS of the cluster, and is still on the network of the node" finds_it_like_others
