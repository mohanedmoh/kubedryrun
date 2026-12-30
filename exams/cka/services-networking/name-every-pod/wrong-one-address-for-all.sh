# An ordinary Service has an address of its own, and chooses a Pod for every connection.
kubectl -n choir create service clusterip singers --tcp=8080
echo singers-2.singers.choir.svc.cluster.local > /opt/course/choir/name.txt
