# The node works again, but "systemctl is-enabled kubelet" still says "disabled".
ssh worker sudo sed -i 's/cluster-ca.crt/ca.crt/' /var/lib/kubelet/config.yaml
ssh worker sudo systemctl restart kubelet
kubectl wait node --all --for=condition=Ready --timeout=60s
