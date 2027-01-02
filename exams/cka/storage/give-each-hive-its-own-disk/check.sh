claims_of_their_own() {
  local pod
  for pod in hive-0 hive-1; do
    field "pvc/comb-$pod" '{.status.phase}' Bound # lint: not in the question
    field "pvc/comb-$pod" '{.spec.resources.requests.storage}' 50Mi
    field "pvc/comb-$pod" '{.spec.accessModes[*]}' ReadWriteOnce
  done
}
records_apart() {
  ready statefulset/hive
  prints '^hive-0$' kubectl exec hive-0 -- cat /comb/owner.txt
  prints '^hive-1$' kubectl exec hive-1 -- cat /comb/owner.txt
}

check 3 "Every Pod has a claim of its own" claims_of_their_own
check 3 "Every hive reads only its own record" records_apart
