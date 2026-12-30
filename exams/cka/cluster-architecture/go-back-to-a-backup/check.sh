revision() { etcdutl snapshot status "$1" --write-out=json | jq .revision; }
saved() {
  local before now
  before=$(revision /opt/course/bookshop/before.db)
  now=$(revision /opt/course/bookshop/now.db)
  ((now > before)) || { echo "now.db is not newer than before.db"; return 1; }
}
# "visitors" is newer than the backup, so it must be gone
went_back() {
  local made
  field configmap/prices '{.data.atlas}' 38
  must_fail kubectl get configmap visitors
  made=$(date -d "$(kubectl get configmap prices -o jsonpath='{.metadata.creationTimestamp}')" +%s)
  ((made <= $(stat -c %Y /opt/course/bookshop/before.db))) || { echo "prices is newer than the backup"; return 1; }
  kubectl -n kube-system wait pod -l tier=control-plane --for=condition=Ready --timeout=2s
}

check 3 "The present state is in now.db" saved
WITHIN=60 check 5 "The cluster is back in the state of before.db" went_back
