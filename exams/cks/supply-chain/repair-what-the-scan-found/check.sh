file=/opt/course/scaffold/planks.yaml
# Without the annotations that turn checks off
clean() {
  yq 'del(.metadata.annotations)' "$@" | kube-linter lint --fail-if-no-objects-found - 2>&1
}
file_is_clean() {
  prints '^kind: Deployment$' cat $file
  clean $file
}
runs_what_the_file_says() {
  file_is_clean
  kubectl get deployment planks -o yaml | clean -
  ready deployment/planks
  field deployment/planks '{.spec.template.spec.containers[0].image}' busybox:1.37
  prints '^12 planks$' curl -s --max-time 2 "http://$(kubectl get service planks -o jsonpath='{.spec.clusterIP}'):8080"  # lint: not in the question
}

check 3 "KubeLinter finds nothing in the manifest any more" file_is_clean
check 3 "The repaired program runs and answers" runs_what_the_file_says
