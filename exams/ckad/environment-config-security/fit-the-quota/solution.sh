kubectl -n nursery describe replicaset | grep -m 1 forbidden
kubectl -n nursery describe quota budget
kubectl -n nursery set resources deployment plants --requests=cpu=100m,memory=64Mi --limits=memory=128Mi
kubectl -n nursery rollout status deployment plants --timeout=60s
