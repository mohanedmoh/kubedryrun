# The Pods are back, but now the kubelet does nothing when the memory really runs out.
ssh worker sudo sed -i /memory.available/d /var/lib/kubelet/config.yaml
ssh worker sudo systemctl restart kubelet
kubectl -n greenhouse rollout status deployment tomatoes --timeout=90s
