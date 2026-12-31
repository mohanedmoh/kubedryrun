# Chance decides who gets a request, so ask every Pod behind the Service
every_pod_answers() {
  local address count=0
  for address in $(kubectl get endpointslices -l kubernetes.io/service-name=tickets \
    -o jsonpath='{range .items[*]}{.endpoints[*].addresses[0]}{" "}{end}'); do
    prints 'Blue Quartet' curl -s --max-time 2 "http://$address"
    count=$((count + 1))
  done
  ((count == 2)) || { echo "$count Pods are behind the Service tickets, not 2"; return 1; }
  prints 'Blue Quartet' kubectl exec guest -- wget -qO- -T2 http://tickets
}
trial_goes_on() {
  every_pod_answers
  prints 'the trial' kubectl exec guest -- wget -qO- -T2 http://tickets-trial
  field deployment/tickets-trial '{.spec.replicas} {.spec.template.metadata.labels.app}' '1 tickets'
}

check 3 "Every Pod behind the Service tickets answers" every_pod_answers
check 2 "The trial goes on as before" trial_goes_on
