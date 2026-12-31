# The first way in is a Service with a node port, the second one a port of the host in the Pod
kubectl -n fortress get services
kubectl -n fortress get pods -o json | jq -r '.items[] | "\(.metadata.name) \(.spec.containers[].ports[]?.hostPort)"'

kubectl -n fortress patch service well --patch='{"spec": {"type": "ClusterIP"}}'
kubectl -n fortress patch deployment kitchen --type=json \
  --patch='[{"op": "remove", "path": "/spec/template/spec/containers/0/ports/0/hostPort"}]'
kubectl -n fortress rollout status deployment kitchen --timeout=60s
