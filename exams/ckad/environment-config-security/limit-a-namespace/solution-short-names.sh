# "cpu" means "requests.cpu" here, and Kubernetes makes 1Gi of 1024Mi
kubectl -n university create quota campus --hard=cpu=1000m,memory=1024Mi,pods=5
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: LimitRange
metadata:
  name: room
  namespace: university
spec:
  limits:
  - type: Container
    defaultRequest: {cpu: 0.1, memory: 64Mi}
    default: {memory: 128Mi}
    max: {memory: 256Mi}
YAML
