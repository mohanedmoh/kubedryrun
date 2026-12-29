# Helm knows nothing about this, and the next upgrade would undo it.
kubectl -n garden scale deployment seeds --replicas=3
kubectl -n garden delete deployment tools
kubectl -n garden rollout status deployment seeds --timeout=60s
