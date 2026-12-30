# The node reports MemoryPressure, and the Pods say how much memory the kubelet wants to keep free
kubectl describe node "$(kubectl get node -o name | grep worker | cut -d / -f 2)"
kubectl -n greenhouse describe pods | grep -m 1 'Threshold quantity'

ssh worker sudo sed -i "'s/memory.available:.*/memory.available: 200Mi/'" /var/lib/kubelet/config.yaml
ssh worker sudo systemctl restart kubelet
kubectl -n greenhouse rollout status deployment tomatoes --timeout=90s
