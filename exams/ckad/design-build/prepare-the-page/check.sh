pages() {
  local pods pod
  ready deployment/window
  pods=$(kubectl get pod -l app=window --field-selector status.phase=Running -o jsonpath='{.items[*].metadata.name}')
  for pod in $pods; do
    prints "^Toys from $pod$" kubectl exec "$pod" -c nginx -- wget -qO- http://127.0.0.1
  done
}
written_before() {
  pages
  prints '^busybox:1.37$' kubectl get deployment window -o jsonpath='{.spec.template.spec.initContainers[?(@.name=="page")].image}'
}

check 3 "Every Pod shows its own page" pages
check 2 "The init container page writes it" written_before
