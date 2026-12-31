# With NoSchedule, the Pods of flowers stay where they are.
node=$(kubectl get node -o name | grep worker | cut -d / -f 2)
kubectl label node "$node" cooling=yes
kubectl taint node "$node" cooling=yes:NoSchedule
