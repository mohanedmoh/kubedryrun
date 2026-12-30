# With NoSchedule, the Pods of flowers stay where they are.
node=$(kubectl get node -o name | grep worker)
kubectl label "$node" cooling=yes
kubectl taint "$node" cooling=yes:NoSchedule
