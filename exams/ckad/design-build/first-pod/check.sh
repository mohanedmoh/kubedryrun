pod_runs() {
  field pod/hut '{.spec.containers[0].name} {.spec.containers[0].image}' "roof nginx:1.29-alpine"
  ready pod/hut
}
details() {
  pod_runs
  field pod/hut '{.spec.containers[0].ports[0].containerPort}' 80
  prints '^low$' kubectl exec hut -- printenv TIDE
}

check 2 "The Pod hut runs with the container roof" pod_runs
check 1 "It has the label view=sea" field pod/hut '{.metadata.labels.view}' sea
check 2 "The container has its port and its variable" details
