# After "kubectl drain", the node accepts no Pods until somebody allows it again.
new=/opt/course/foundry/v1.37.4
sudo cp $new/kubeadm /usr/bin/kubeadm
sudo kubeadm upgrade apply v1.37.4 --yes --ignore-preflight-errors=SystemVerification
node=$(kubectl get node -l node-role.kubernetes.io/control-plane -o name)
kubectl drain "$node" --ignore-daemonsets --delete-emptydir-data
# A program that runs cannot be overwritten
sudo systemctl stop kubelet
sudo cp $new/kubelet $new/kubectl /usr/bin/
sudo systemctl start kubelet
kubectl wait "$node" --for=condition=Ready --timeout=60s
kubectl get nodes
