# NoSchedule does not send anybody away, so the Pods have to go by hand
node=$(kubectl get node -o name | grep worker)
kubectl taint "$node" cooling=yes:NoSchedule
kubectl -n fishmarket rollout restart deployment flowers
kubectl -n fishmarket rollout status deployment flowers --timeout=60s
kubectl label "$node" cooling=yes
