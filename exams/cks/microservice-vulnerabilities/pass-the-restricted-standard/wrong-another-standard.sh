# "baseline" still accepts containers that run as root and keep the usual capabilities.
kubectl label namespace mint pod-security.kubernetes.io/enforce=baseline pod-security.kubernetes.io/warn=restricted
kubectl -n mint patch deployment press --type=json \
  --patch='[{"op": "remove", "path": "/spec/template/spec/containers/0/securityContext"}]'
kubectl -n mint rollout status deployment press --timeout=60s
