# The StatefulSet names the Service that it needs. A headless one has no address and leads to the Pods themselves
kubectl -n choir get statefulset singers -o jsonpath='{.spec.serviceName}{"\n"}'
kubectl -n choir create service clusterip singers --clusterip=None --tcp=8080
echo singers-2.singers.choir.svc.cluster.local > /opt/course/choir/name.txt
