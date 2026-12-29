from_folder() {
  kubectl kustomize "/opt/course/opera/$1" | kubectl create --dry-run=client -o json -f - |
    jq -r '[.metadata.name, .metadata.namespace, .spec.replicas, .spec.template.spec.containers[0].image] | join(" ")'
}
# The real folder "base" is still the original, and "staging" uses it instead of a copy
staging_uses_base() {
  prints '^staging-tickets opera 3 nginx:1.29-alpine$' from_folder staging
  prints '^tickets \S* ?1 nginx:1.28-alpine$' from_folder base
  prints '\.\./base' cat /opt/course/opera/staging/[kK]ustomization*
}
staging_runs() {
  field deployment/staging-tickets '{.spec.template.spec.containers[0].image}' nginx:1.29-alpine
  ready deployment/staging-tickets
  field deployment/staging-tickets '{.status.readyReplicas}' 3
}

check 4 "The kustomization changes what the question asks for" staging_uses_base
check 2 "The staging environment runs in the cluster" staging_runs
