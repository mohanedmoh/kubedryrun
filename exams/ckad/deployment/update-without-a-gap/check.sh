no_gap() {
  field deployment/ferry '{.spec.strategy.type}' RollingUpdate # lint: not in the question
  prints '^(1|25%)$' kubectl get deployment ferry -o jsonpath='{.spec.strategy.rollingUpdate.maxSurge}'
  prints '^0%?$' kubectl get deployment ferry -o jsonpath='{.spec.strategy.rollingUpdate.maxUnavailable}'
}
new_version_runs() {
  ready deployment/ferry
  field deployment/ferry '{.spec.replicas}' 4
  field deployment/ferry '{.spec.template.spec.containers[0].image}' nginx:1.29-alpine
}

check 3 "An update never leaves fewer than 4 Pods available" no_gap
check 3 "All 4 Pods run the new version" new_version_runs
