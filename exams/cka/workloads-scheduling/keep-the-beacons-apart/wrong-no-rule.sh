kubectl -n headland create deployment beacon --image=nginx:1.28-alpine --replicas=2
kubectl -n headland rollout status deployment beacon --timeout=60s
