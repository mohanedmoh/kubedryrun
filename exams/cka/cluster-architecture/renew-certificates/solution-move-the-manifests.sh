sudo kubeadm certs check-expiration | grep '^apiserver ' > /opt/course/clockwork/ends.txt
sudo kubeadm certs renew all
sudo mv /etc/kubernetes/manifests /etc/kubernetes/stopped
while sudo crictl ps | grep -E 'etcd|kube-(apiserver|controller-manager|scheduler)'; do sleep 1; done
sudo mv /etc/kubernetes/stopped /etc/kubernetes/manifests
