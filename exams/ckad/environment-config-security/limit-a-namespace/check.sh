# "cpu" and "requests.cpu" mean the same in a quota
quota() { kubectl get quota campus -o json | jq -r ".spec.hard | .[\"requests.$1\"] // .$1"; }
quota_is_right() {
  prints '^1$' quota cpu
  prints '^1Gi$' quota memory
  field quota/campus '{.spec.hard.pods}' 5
}
# Asks the API server what it would make of a Pod, without creating it
trial() { kubectl run trial --image=busybox:1.37 --dry-run=server -o json | jq -cS '.spec.containers[0].resources'; }
with_limit() {
  kubectl run trial --image=busybox:1.37 --dry-run=server -o name \
    --overrides="{\"spec\": {\"containers\": [{\"name\": \"trial\", \"image\": \"busybox:1.37\", \"resources\": {\"limits\": {\"memory\": \"$1\"}}}]}}"
}
defaults() {
  kubectl get limitrange room
  prints '"requests":\{"cpu":"100m","memory":"64Mi"\}' trial
  prints '"limits":\{"memory":"128Mi"\}' trial
}
nothing_bigger() {
  kubectl get limitrange room
  with_limit 256Mi
  must_fail with_limit 257Mi
}

check 3 "The quota limits what all Pods together may request" quota_is_right
check 2 "A container without settings gets the default values" defaults
check 2 "No container may get more than 256Mi of memory" nothing_bigger
