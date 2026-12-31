# kubectl needs the API server, but crictl asks the container runtime
sudo crictl ps --all --name kube-apiserver
sudo crictl logs "$(sudo crictl ps --all --quiet --name kube-apiserver | head -n 1)" 2>&1 |
  grep 127.0.0.1:2397 | tail -n 1 > /opt/course/tramway/error.txt

# etcd listens on another port than the API server believes
sudo grep listen-client-urls /etc/kubernetes/manifests/etcd.yaml
sudo sed -i 's|127.0.0.1:2397|127.0.0.1:2379|' /etc/kubernetes/manifests/kube-apiserver.yaml

# If the machine has started while the API server was down, the kubelet keeps the old Pod, whatever the file says now.
# Only a kubelet that starts again takes the new one. In the other case this does no harm
sudo systemctl restart kubelet
until kubectl get --raw=/readyz; do sleep 1; done
