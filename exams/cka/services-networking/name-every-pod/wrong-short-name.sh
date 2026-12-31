# This name only works in the same namespace.
kubectl -n choir create service clusterip singers --clusterip=None --tcp=8080
echo singers-2.singers > /opt/course/choir/name.txt
