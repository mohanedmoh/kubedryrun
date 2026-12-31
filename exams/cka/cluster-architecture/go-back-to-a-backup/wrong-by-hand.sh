sudo etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /opt/course/bookshop/now.db

# The ConfigMap is there again, but everything else is not as it was at the time of the backup.
kubectl -n bookshop create configmap prices --from-literal=novel=12 --from-literal=atlas=38
