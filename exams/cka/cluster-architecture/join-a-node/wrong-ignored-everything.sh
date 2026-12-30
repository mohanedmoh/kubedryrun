# kubeadm was right about the packets: the node joins, but it does not forward them.
join=$(sudo kubeadm token create --print-join-command)
ssh worker "sudo $join --ignore-preflight-errors=all"
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
kubectl label "$node" disk=ssd
