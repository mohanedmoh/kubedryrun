passes() {
  local id
  for id in "$@"; do
    prints "^\[PASS\] $id " kube-bench run --benchmark cis-2.0 --targets master,etcd --check "$id"
  done
}
runs_again() {
  local port
  # Without a role, an account may do nothing. Before the work, everybody may do everything
  must_fail kubectl auth can-i list secrets --as=system:serviceaccount:barracks:default
  kubectl get --raw=/readyz # asks etcd too
  # The controller manager and the scheduler are asked directly. If their Pods start while the API server is away,
  # it can take more than a minute until "kubectl get pod" shows them again
  for port in 10257 10259; do
    prints '^ok$' curl --silent --insecure --max-time 2 "https://127.0.0.1:$port/healthz" # lint: not in the question
  done
}

check 1 "1.1.13: only root can read the files of the administrators" passes 1.1.13
WITHIN=60 check 2 "1.2.6, 1.2.7, 1.2.8: the API server asks Node and RBAC" passes 1.2.6 1.2.7 1.2.8
check 1 "1.2.14: a node may only change itself" passes 1.2.14
check 1 "1.3.2: the controller manager shows no profiling data" passes 1.3.2
check 1 "2.2: etcd wants a certificate from its clients" passes 2.2
WITHIN=60 check 2 "The control plane runs again" runs_again
