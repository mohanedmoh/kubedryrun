log=/var/log/kubernetes/audit/audit.log
# Each try asks for something with a new name, so that nothing old in the log can be mistaken for it
levels() { # <name> <request to kubectl...>
  local name=$1 found
  shift
  "$@" > /dev/null 2>&1 || true
  found=$(grep -F "$name" $log | jq -r '"\(.verb) \(.objectRef.resource) \(.level) \(.stage)"')
  echo "${found:-nothing}"
}
secrets_and_configmaps() {
  local name
  name=probe-$RANDOM$RANDOM
  prints '^get secrets Metadata ResponseComplete$' levels $name kubectl get secret $name
  prints '^get configmaps Metadata ResponseComplete$' levels $name-map kubectl get configmap $name-map
}
pods_with_everything() {
  local name
  name=probe-$RANDOM$RANDOM
  prints '^create pods RequestResponse ResponseComplete$' levels $name kubectl run $name --image=busybox:1.37 --dry-run=server
  prints '^delete pods RequestResponse ResponseComplete$' levels $name-gone kubectl delete pod $name-gone
}
nothing_else() {
  local name
  name=probe-$RANDOM$RANDOM
  secrets_and_configmaps
  prints '^nothing$' levels $name-pod kubectl get pod $name-pod
  prints '^nothing$' levels $name-other kubectl --namespace default run $name-other --image=busybox:1.37 --dry-run=server
  prints '^nothing$' levels $name-service kubectl get service $name-service
  # Only new requests count, because an earlier policy of the learner may have recorded this stage
  if { levels $name-read kubectl get secret $name-read; levels $name-gone kubectl delete pod $name-gone; } | grep RequestReceived; then
    echo "The log has the stage RequestReceived"
    return 1
  fi
}
limits() {
  local setting
  # One that cannot start shows its flags for a moment too
  kubectl get --raw=/readyz
  for setting in maxage=7 maxbackup=2 maxsize=50; do
    pgrep -f "^kube-apiserver .*--audit-log-$setting( |\$)" || { echo "The API server does not run with --audit-log-$setting"; return 1; }
  done
}

WITHIN=60 check 3 "Requests for Secrets and ConfigMaps are recorded without their content" secrets_and_configmaps
check 2 "New and deleted Pods in chancery are recorded with everything" pods_with_everything
check 1 "Nothing else is recorded" nothing_else
check 2 "Old files are limited in age, number and size" limits
