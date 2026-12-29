pod() { kubectl get pod -l app=catalogue --field-selector status.phase=Running -o json; }
never_crashed() {
  local found
  ready deployment/catalogue
  prints 'the catalogue is open' kubectl logs deployment/catalogue -c catalogue
  prints 'nc -z -w 2 books-db 6379' kubectl get deployment catalogue -o jsonpath='{.spec.template.spec.containers[0].command}'
  found=$(pod | jq -r '.items[0].status.containerStatuses[0].restartCount')
  [[ $found == 0 ]] || { echo "the container catalogue has crashed $found times"; return 1; }
}
waited_first() {
  never_crashed
  prints '^busybox:1.37 Completed$' jq -r '.items[0] | (.spec.initContainers[] | select(.name == "wait-for-db") | .image)
    + " " + (.status.initContainerStatuses[] | select(.name == "wait-for-db") | .state.terminated.reason)' <<<"$(pod)"
}

check 1 "The database runs" field deployment/books-db '{.status.readyReplicas}' 1
check 5 "The application waited for the database and never crashed" waited_first
