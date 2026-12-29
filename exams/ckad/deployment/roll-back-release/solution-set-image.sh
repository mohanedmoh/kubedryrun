# The old image is still in the history: kubectl rollout history deployment/tickets --revision=2
kubectl -n cinema set image deployment/tickets nginx=nginx:1.29-alpine
kubectl -n cinema rollout status deployment/tickets --timeout=60s
kubectl -n cinema rollout history deployment/tickets > /opt/course/cinema/history.txt
