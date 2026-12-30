for name in $(kubectl -n workshop get deployments -o jsonpath='{.items[*].metadata.name}'); do
  echo "== $name"
  kubectl -n workshop exec "deployment/$name" -- ps
done
# In lathe, there is a "night-shift"
kubectl -n workshop exec deployment/lathe -- ps > /opt/course/workshop/processes.txt
kubectl -n workshop scale deployment lathe --replicas=0
