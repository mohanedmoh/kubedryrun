# The port may be given by its number or by its name
probe() {
  local path=$1 page=$2 period=$3
  field deployment/portal "{.spec.template.spec.containers[0].$path.httpGet.path}" "$page"
  field deployment/portal "{.spec.template.spec.containers[0].$path.periodSeconds}" "$period"
  prints '^(80|http)$' kubectl get deployment portal \
    -o jsonpath="{.spec.template.spec.containers[0].$path.httpGet.port}"
}
liveness() {
  probe livenessProbe /alive 10
  field deployment/portal '{.spec.template.spec.containers[0].livenessProbe.initialDelaySeconds}' 15
}
rolled_out() {
  ready deployment/portal
  prints Readiness kubectl describe pod -l app=portal
  prints Liveness kubectl describe pod -l app=portal
}

check 2 "The readiness probe is right" probe readinessProbe /ready 5
check 2 "The liveness probe is right" liveness
check 1 "The Pod with both probes is ready" rolled_out
