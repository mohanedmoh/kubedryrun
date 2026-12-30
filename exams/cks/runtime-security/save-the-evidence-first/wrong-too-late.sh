# When the Pod is gone, there is no process left to list.
kubectl -n workshop scale deployment lathe --replicas=0
kubectl -n workshop wait --for=delete pod -l app=lathe --timeout=60s
kubectl -n workshop exec deployment/lathe -- ps > /opt/course/workshop/processes.txt || true
