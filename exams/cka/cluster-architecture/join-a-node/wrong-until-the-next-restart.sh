ssh worker sudo sysctl -w net.ipv4.ip_forward=1
join=$(sudo kubeadm token create --print-join-command)
ssh worker "sudo $join --ignore-preflight-errors=SystemVerification"
until kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name | grep node; do sleep 1; done
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
kubectl label "$node" disk=ssd
