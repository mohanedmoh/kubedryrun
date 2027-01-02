# NoExecute alone also keeps new Pods away, but a second taint for that does no harm
node=$(kubectl get node -o name | grep worker | cut -d / -f 2)
kubectl label node "$node" cooling=yes
kubectl taint node "$node" cooling=yes:NoSchedule cooling=yes:NoExecute
