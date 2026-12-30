# This quota is about what Pods may get at most, and not about what they request.
kubectl -n university create quota campus --hard=limits.cpu=1,limits.memory=1Gi,pods=5
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: LimitRange
metadata:
  name: room
  namespace: university
spec:
  limits:
  - type: Container
    defaultRequest: {cpu: 100m, memory: 64Mi}
    default: {cpu: 100m, memory: 128Mi}
    max: {memory: 256Mi}
YAML
