# Another port is found just as quickly.
kubectl -n fortress patch service well --type=json --patch='[{"op": "replace", "path": "/spec/ports/0/nodePort", "value": 31119}]'
kubectl -n fortress patch deployment kitchen --type=json \
  --patch='[{"op": "remove", "path": "/spec/template/spec/containers/0/ports/0/hostPort"}]'
kubectl -n fortress rollout status deployment kitchen --timeout=60s
