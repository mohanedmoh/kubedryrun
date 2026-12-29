resources() { kubectl get deployment plants -o jsonpath="{.spec.template.spec.containers[0].resources.$1}"; }
memory_is_set() {
  prints '^64Mi$' resources requests.memory
  prints '^128Mi$' resources limits.memory
}
all_pods_run() {
  memory_is_set
  prints '^(100m|0\.1)$' resources requests.cpu # lint: not in the question
  field resourcequota/budget '{.spec.hard.requests\.cpu} {.spec.hard.requests\.memory} {.spec.hard.limits\.memory}' "300m 256Mi 512Mi"
  ready deployment/plants
  field deployment/plants '{.status.readyReplicas}' 3
}

check 2 "The container asks for 64Mi of memory and gets 128Mi at most" memory_is_set
check 4 "All Pods run within the quota" all_pods_run
