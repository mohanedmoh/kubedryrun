both_run() {
  ready deployment/ferry-green
  field deployment/ferry-green '{.status.readyReplicas}' 2
  field deployment/ferry-blue '{.status.readyReplicas}' 2
}
only_green_answers() {
  local ip
  ip=$(kubectl get service ferry -o jsonpath='{.spec.clusterIP}')
  for _ in $(seq 20); do
    prints 'Server: nginx/1\.29' curl -sI --max-time 1 "http://$ip"
  done
}

check 2 "ferry-green is ready, and ferry-blue still runs" both_run
check 3 "Every request to the Service reaches green" only_green_answers
