# How many Pods with each version get requests from the Service
behind_the_service() {
  local names
  names=$(kubectl get endpointslices -l kubernetes.io/service-name=map -o json |
    jq -r '.items[].endpoints[]? | select(.conditions.ready) | .targetRef.name')
  # shellcheck disable=SC2086 # several names
  kubectl get pod $names -o json | jq -r '[.items[].spec.containers[0].image] | group_by(.)[] | "\(length) of \(.[0])"'
}
canary_gets_requests() {
  ready deployment/map-canary
  prints '^[1-9] of nginx:1.29-alpine$' behind_the_service
}
one_in_five() {
  canary_gets_requests
  prints '^1 of nginx:1.29-alpine$' behind_the_service
  prints '^4 of nginx:1.28-alpine$' behind_the_service
}

check 3 "The new version gets requests from the Service" canary_gets_requests
check 3 "One of five Pods runs the new version" one_in_five
