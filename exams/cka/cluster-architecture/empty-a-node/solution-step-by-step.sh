node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
kubectl cordon "$node"
kubectl -n ballroom get pod guest -o yaml > /opt/course/ballroom/guest.yaml
kubectl -n ballroom delete pod guest
kubectl drain "$node" --ignore-daemonsets --delete-emptydir-data
kubectl -n ballroom rollout status deployment dancers --timeout=60s
