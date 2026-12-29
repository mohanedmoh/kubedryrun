kubectl -n nursery delete quota budget
kubectl -n nursery rollout restart deployment plants
kubectl -n nursery rollout status deployment plants --timeout=60s
