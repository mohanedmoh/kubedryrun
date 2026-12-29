pods_are_unchanged() {
  field deployment/stream '{.spec.template.metadata.labels}' '{"app":"stream","tier":"frontend"}'
  field deployment/stream '{.spec.template.spec.containers[0].ports[0].containerPort}' 80
}
finds_the_pods() {
  local found
  pods_are_unchanged
  found=$(kubectl get endpointslices -l kubernetes.io/service-name=stream -o json | jq '[.items[].endpoints[]?] | length')
  [[ $found == 2 ]] || { echo "the Service has $found Pods behind it, expected 2"; return 1; }
}
answers() {
  pods_are_unchanged
  prints 'Welcome to nginx' curl -s --max-time 2 "http://$(kubectl get service stream -o jsonpath='{.spec.clusterIP}'):8000"
}

check 2 "The Service finds the Pods" finds_the_pods
check 3 "The Service answers on port 8000" answers
