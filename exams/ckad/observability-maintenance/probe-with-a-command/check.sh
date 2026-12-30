# What a probe does, in one line. The command may also be started by a shell
probe() {
  kubectl get deployment pumps -o json | jq -r ".spec.template.spec.containers[0].$1 |
    \"\(.exec.command | join(\" \")), every \(.periodSeconds) seconds, \(.failureThreshold) times\""
}
running() {
  ready deployment/pumps
  prints 'the pumps are running' kubectl logs deployment/pumps
  prints 'cat /tmp/running, every 5 seconds' probe livenessProbe
  prints '^0( 0)*$' kubectl get pod -l app=pumps --field-selector status.phase=Running \
    -o jsonpath='{.items[*].status.containerStatuses[0].restartCount}'
}

check 2 "The liveness probe is right" prints 'cat /tmp/running, every 5 seconds, 2 times$' probe livenessProbe
check 2 "The startup probe gives the application 60 seconds" prints 'cat /tmp/running, every 5 seconds, 12 times$' probe startupProbe
WITHIN=30 check 2 "The application has started without a restart" running
