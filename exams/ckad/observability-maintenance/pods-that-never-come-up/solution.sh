# The column STATUS has the reason, and the events have the whole message
kubectl -n tannery get pods
kubectl -n tannery events --types=Warning
kubectl -n tannery get pods -o jsonpath='{.items[0].status.containerStatuses[0].state.waiting.reason}' > /opt/course/tannery/reason.txt

kubectl -n tannery set image replicaset leather nginx=nginx:1.29-alpine
# A ReplicaSet does not touch the Pods that are already there. It only makes new ones from its changed template
kubectl -n tannery delete pod -l app=leather
kubectl -n tannery wait pod -l app=leather --for=condition=Ready --timeout=60s
