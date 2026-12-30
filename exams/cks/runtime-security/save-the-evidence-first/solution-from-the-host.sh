# The host sees the processes of all containers. The name in brackets is the one of a script
sudo ps -eo pid,comm,args | grep night-shift
container=$(sudo crictl ps --namespace workshop --label app=lathe --quiet)
sudo crictl exec "$container" ps -o pid,comm,args | tee /opt/course/workshop/processes.txt
kubectl -n workshop patch deployment lathe --patch='{"spec": {"replicas": 0}}'
