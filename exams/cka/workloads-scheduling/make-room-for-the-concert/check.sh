class_is_right() {
  field priorityclass/orchestra-concert '{.value}' 100000
  must_fail grep true <(kubectl get priorityclass orchestra-concert -o jsonpath='{.globalDefault}')
}
concert_has_the_port() {
  ready deployment/concert
  field deployment/concert '{.spec.template.spec.priorityClassName}' orchestra-concert
  prints 'Welcome to the concert' curl -s --max-time 2 http://localhost:7070
}
rehearsal_waits() {
  concert_has_the_port
  field deployment/rehearsal '{.spec.replicas}{.spec.template.spec.priorityClassName}' 1
  prints '^Pending$' kubectl get pods -l app=rehearsal -o jsonpath='{.items[*].status.phase}'
}

check 2 "The PriorityClass exists, and is not the default" class_is_right
check 3 "The Pod of the concert runs on port 7070 of the node" concert_has_the_port
check 1 "The rehearsal waits for the port" rehearsal_waits
