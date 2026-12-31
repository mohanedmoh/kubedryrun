# Programs inside the cluster still need the Service.
kubectl -n fortress delete service well
kubectl -n fortress patch deployment kitchen --type=json \
  --patch='[{"op": "remove", "path": "/spec/template/spec/containers/0/ports/0/hostPort"}]'
kubectl -n fortress rollout status deployment kitchen --timeout=60s
