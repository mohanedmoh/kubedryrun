# Undoing twice brings the broken release back. The history shows the way out.
kubectl -n cinema rollout undo deployment/tickets
kubectl -n cinema rollout status deployment/tickets --timeout=60s
kubectl -n cinema rollout undo deployment/tickets
kubectl -n cinema rollout history deployment/tickets
kubectl -n cinema rollout undo deployment/tickets
kubectl -n cinema rollout status deployment/tickets --timeout=60s
kubectl -n cinema rollout history deployment/tickets > /opt/course/cinema/history.txt
