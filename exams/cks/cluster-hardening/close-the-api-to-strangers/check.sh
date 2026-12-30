# What somebody without a login gets
stranger() { # <status code> <path>
  prints "^$1\$" curl -sk --max-time 3 -o /dev/null -w '%{http_code}\n' "https://127.0.0.1:6443$2"
}
cluster_is_closed() {
  stranger 403 /api/v1/nodes
  stranger 403 /api/v1/services
}
namespace_is_closed() {
  stranger 403 /api/v1/namespaces/tollgate/configmaps
  stranger 403 /api/v1/namespaces/tollgate/pods
}
others_keep_theirs() {
  namespace_is_closed
  kubectl auth can-i list pods --as=jo --as-group=tollgate-developers
  kubectl auth can-i get configmaps --as=jo --as-group=tollgate-developers
  # Load balancers and new nodes ask without a login
  stranger 200 /livez
  stranger 200 /api/v1/namespaces/kube-public/configmaps/cluster-info
}

check 2 "Nobody reads nodes and Services without a login" cluster_is_closed
check 2 "Nobody reads the namespace tollgate without a login" namespace_is_closed
check 2 "The developers and Kubernetes itself keep their rights" others_keep_theirs
