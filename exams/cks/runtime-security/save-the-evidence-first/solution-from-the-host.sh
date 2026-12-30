# The host sees the processes of all containers. The name in brackets is the one of a script
sudo ps -eo pid,comm,args | grep night-shift
# containerd knows the labels of the Pod only for the Pod itself
pod=$(sudo crictl pods --namespace workshop --label app=lathe --state ready --quiet)
container=$(sudo crictl ps --pod "$pod" --quiet)
sudo crictl exec "$container" ps -o pid,comm,args | tee /opt/course/workshop/processes.txt
kubectl -n workshop patch deployment lathe --patch='{"spec": {"replicas": 0}}'
