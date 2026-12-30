# The ReplicaSet is right, but its old Pods still wait for the image that does not exist.
echo ImagePullBackOff > /opt/course/tannery/reason.txt
kubectl -n tannery set image replicaset leather nginx=nginx:1.29-alpine
