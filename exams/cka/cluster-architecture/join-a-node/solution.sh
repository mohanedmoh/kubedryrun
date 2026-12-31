ssh worker <<'END'
echo "net.ipv4.ip_forward = 1" | sudo tee /etc/sysctl.d/k8s.conf
sudo sysctl --system
END

# Prints the whole command with a new token
join=$(sudo kubeadm token create --print-join-command)
echo "$join"
ssh worker "sudo $join --ignore-preflight-errors=SystemVerification"
ssh worker sudo systemctl enable kubelet

# The kubelet needs a moment to register the node
until kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name | grep node; do sleep 1; done
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
kubectl label "$node" disk=ssd
