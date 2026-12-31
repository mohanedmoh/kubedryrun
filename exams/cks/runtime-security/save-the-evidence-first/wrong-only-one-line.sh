# The task asks for the whole list.
kubectl -n workshop exec deployment/lathe -- ps | grep night-shift > /opt/course/workshop/processes.txt
kubectl -n workshop scale deployment lathe --replicas=0
