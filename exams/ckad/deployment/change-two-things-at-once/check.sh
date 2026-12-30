new_version_runs() {
  field deployment/machines '{.spec.template.spec.containers[0].image}' nginx:1.29-alpine
  ready deployment/machines
  field deployment/machines '{.status.readyReplicas}' 3
  prints '^wool$' kubectl exec deployment/machines -- printenv PROGRAM
}
# Every version that was rolled out has a revision and a ReplicaSet of its own
one_rollout() {
  new_version_runs
  field deployment/machines '{.metadata.annotations.deployment\.kubernetes\.io/revision}' 2 # lint: not in the question
}
reason() {
  new_version_runs
  prints '^[0-9]+ +the wool program *$' kubectl rollout history deployment machines
}

check 2 "All replicas run the new version" new_version_runs
check 2 "Both changes went out in one rollout" one_rollout
check 1 "The history shows the reason" reason
