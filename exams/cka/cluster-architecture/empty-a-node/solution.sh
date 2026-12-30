kubectl get pod -A -o wide
kubectl -n ballroom get pod guest -o yaml > /opt/course/ballroom/guest.yaml

node=$(kubectl get node -o name | grep worker)
# --force also deletes Pods that belong to nobody
kubectl drain "$node" --ignore-daemonsets --delete-emptydir-data --force
kubectl -n ballroom rollout status deployment dancers --timeout=60s
