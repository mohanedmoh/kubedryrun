# The addresses and certificates are in the manifest of etcd
sudo grep -E 'listen-client|cert-file|key-file|trusted-ca' /etc/kubernetes/manifests/etcd.yaml
sudo etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /opt/course/bookshop/now.db

# Without their manifests, the kubelet stops etcd and the API server
sudo mkdir /etc/kubernetes/stopped
sudo mv /etc/kubernetes/manifests/etcd.yaml /etc/kubernetes/manifests/kube-apiserver.yaml /etc/kubernetes/stopped/
while sudo crictl ps | grep -E 'etcd|kube-apiserver'; do sleep 1; done

sudo mv /var/lib/etcd/member /var/lib/etcd-old
sudo etcdutl snapshot restore /opt/course/bookshop/before.db --data-dir /var/lib/etcd-new
sudo mv /var/lib/etcd-new/member /var/lib/etcd/
sudo mv /etc/kubernetes/stopped/* /etc/kubernetes/manifests/
until kubectl get --raw=/readyz; do sleep 1; done
# These two still remember the newer state
sudo crictl ps --quiet --name 'kube-controller-manager|kube-scheduler' | xargs sudo crictl --timeout 30s stop
