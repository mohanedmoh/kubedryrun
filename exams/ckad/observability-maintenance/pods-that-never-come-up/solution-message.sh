# The message in the events is a reason too. It says more than the word in the column STATUS
kubectl -n tannery events --types=Warning | grep -o 'Failed to pull image.*' > /opt/course/tannery/reason.txt
kubectl -n tannery set image replicaset leather nginx=nginx:1.29-alpine
kubectl -n tannery delete pod -l app=leather
kubectl -n tannery wait pod -l app=leather --for=condition=Ready --timeout=60s
