sudo etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /opt/course/bookshop/now.db

# etcd can also be told to use another folder of the host
sudo etcdutl snapshot restore /opt/course/bookshop/before.db --data-dir /var/lib/etcd-new
sudo sed -i 's|path: /var/lib/etcd$|path: /var/lib/etcd-new|' /etc/kubernetes/manifests/etcd.yaml
until kubectl -n bookshop get configmap prices; do sleep 1; done
