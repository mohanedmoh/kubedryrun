kubectl -n tannery describe pods > /opt/course/tannery/reason.txt
kubectl -n tannery scale replicaset leather --replicas=0
kubectl -n tannery set image replicaset leather nginx=nginx:1.29-alpine
kubectl -n tannery scale replicaset leather --replicas=2
kubectl -n tannery wait replicaset leather --for=jsonpath='{.status.readyReplicas}'=2 --timeout=60s
