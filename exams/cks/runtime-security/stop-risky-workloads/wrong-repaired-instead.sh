# Nobody can look at the old settings any more.
kubectl -n dockyard patch deployment bell --type=json --patch='[{"op": "remove", "path": "/spec/template/spec/hostPID"}]'
kubectl -n dockyard delete deployment depot
kubectl -n dockyard scale deployment crane winch --replicas=0
