kubectl get node
node=$(kubectl get node -o name | grep worker)
kubectl label "$node" cooling=yes

# NoSchedule only counts for new Pods, NoExecute also for those that are there
kubectl taint "$node" cooling=yes:NoExecute
kubectl -n fishmarket get pods -o wide
