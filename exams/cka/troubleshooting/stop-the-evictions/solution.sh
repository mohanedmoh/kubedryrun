# The node reports MemoryPressure, and Pods may use only a small part of its memory: Allocatable is far below Capacity
kubectl describe node "$(kubectl get node -o name | grep worker | cut -d / -f 2)"

# The kubelet wants to keep the rest free
ssh worker sudo grep -A 1 evictionHard /var/lib/kubelet/config.yaml
ssh worker sudo sed -i "'s/memory.available:.*/memory.available: 200Mi/'" /var/lib/kubelet/config.yaml
ssh worker sudo systemctl restart kubelet
kubectl -n greenhouse rollout status deployment tomatoes --timeout=90s
