pod() { kubectl get pod -l app=catalogue --field-selector status.phase=Running -o json; }
never_crashed() {
  local crashes began
  ready deployment/catalogue
  prints 'the catalogue is open' kubectl logs deployment/catalogue -c catalogue
  prints 'nc -z -w 2 books-db 6379' kubectl get deployment catalogue -o jsonpath='{.spec.template.spec.containers[0].command}'
  # When the machine itself starts again, the network comes later than the Pods. What crashes then does not count
  began=$(($(date +%s) - $(ps -o etimes= -p 1)))
  crashes=$(pod | jq --argjson began "$began" '.items[0] | select(.metadata.creationTimestamp | fromdate > $began) | .status.containerStatuses[0].restartCount')
  ((${crashes:-0} == 0)) || { echo "the container catalogue has crashed $crashes times"; return 1; }
}
waited_first() {
  never_crashed
  prints '^busybox:1.37 Completed$' jq -r '.items[0] | (.spec.initContainers[] | select(.name == "wait-for-db") | .image)
    + " " + (.status.initContainerStatuses[] | select(.name == "wait-for-db") | .state.terminated.reason)' <<<"$(pod)"
}

check 1 "The database runs" field deployment/books-db '{.status.readyReplicas}' 1
check 5 "The application waited for the database and never crashed" waited_first
