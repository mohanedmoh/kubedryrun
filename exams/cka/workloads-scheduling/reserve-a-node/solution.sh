kubectl get node
node=$(kubectl get node -o name | grep worker | cut -d / -f 2)
kubectl label node "$node" cooling=yes

# NoSchedule only counts for new Pods, NoExecute also for those that are there
kubectl taint node "$node" cooling=yes:NoExecute
kubectl -n fishmarket get pods -o wide
