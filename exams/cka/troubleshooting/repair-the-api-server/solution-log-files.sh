# The logs of all Pods are files on the node, also those of containers that are gone
sudo sh -c 'cat /var/log/pods/kube-system_kube-apiserver-*/kube-apiserver/*.log' |
  grep 127.0.0.1:2397 | head -n 1 > /opt/course/tramway/error.txt
sudo sed 's|127.0.0.1:2397|127.0.0.1:2379|' /etc/kubernetes/manifests/kube-apiserver.yaml | tee kube-apiserver.yaml
sudo cp kube-apiserver.yaml /etc/kubernetes/manifests/kube-apiserver.yaml

# If the machine has started while the API server was down, the kubelet keeps the old Pod, whatever the file says now.
# Only a kubelet that starts again takes the new one. In the other case this does no harm
sudo systemctl restart kubelet
