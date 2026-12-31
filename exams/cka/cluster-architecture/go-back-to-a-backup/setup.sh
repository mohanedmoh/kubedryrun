save() {
  etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key snapshot save "$1"
}
kubectl create configmap prices --from-literal=novel=12 --from-literal=atlas=38
save /opt/course/bookshop/before.db
kubectl delete configmap prices
kubectl create configmap visitors --from-literal=today=17
