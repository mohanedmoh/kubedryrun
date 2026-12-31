revision() { etcdutl snapshot status "$1" --write-out=json | jq .revision; }
# The ConfigMap "visitors" was made after the backup. So it is in the present state, and gone after going back
saved() {
  local before now
  before=$(revision /opt/course/bookshop/before.db)
  now=$(revision /opt/course/bookshop/now.db)
  ((now > before)) || { echo "now.db is not newer than before.db"; return 1; }
  grep -qaF /registry/configmaps/bookshop/visitors /opt/course/bookshop/now.db ||
    { echo "now.db does not have the state from before you went back"; return 1; }
}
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
