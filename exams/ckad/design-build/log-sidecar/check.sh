both_run() {
  ready deployment/oven
  kubectl exec deployment/oven -c log -- true
  kubectl exec deployment/oven -c oven -- test -s /var/log/oven/oven.log
}
same_lines() {
  local first
  ready deployment/oven
  # The first line is different in every Pod, so nobody can guess it
  first=$(kubectl exec deployment/oven -c oven -- head -n 1 /var/log/oven/oven.log)
  kubectl logs deployment/oven -c log | grep -xF "$first"
  kubectl logs deployment/oven -c log | grep "one more bread"
}

check 2 "The container log runs next to the oven" both_run
check 3 "kubectl logs shows the oven's log file" same_lines
