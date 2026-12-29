# Revision 1 works too, but it is one release too old.
kubectl -n cinema rollout undo deployment/tickets --to-revision=1
kubectl -n cinema rollout status deployment/tickets --timeout=60s
kubectl -n cinema rollout history deployment/tickets > /opt/course/cinema/history.txt
