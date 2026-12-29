last_release_runs() {
  field deployment/tickets '{.spec.template.spec.containers[0].image}' nginx:1.29-alpine
  ready deployment/tickets
  field deployment/tickets '{.status.readyReplicas}' 3
}
history_is_current() {
  local revision
  revision=$(kubectl get deployment tickets -o jsonpath='{.metadata.annotations.deployment\.kubernetes\.io/revision}')
  prints "^$revision\s" cat /opt/course/cinema/history.txt
}

check 3 "All replicas run the release before the update" last_release_runs
check 2 "The history was saved after the rollback" history_is_current
