kubectl -n workshop exec deployment/lathe -- ps > /opt/course/workshop/processes.txt
kubectl -n workshop scale deployment --all --replicas=0
