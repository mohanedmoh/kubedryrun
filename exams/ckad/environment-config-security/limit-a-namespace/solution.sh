kubectl -n university create quota campus --hard=requests.cpu=1,requests.memory=1Gi,pods=5
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: LimitRange
metadata:
  name: room
  namespace: university
spec:
  limits:
  - type: Container
    defaultRequest:
      cpu: 100m
      memory: 64Mi
    default:
      memory: 128Mi
    max:
      memory: 256Mi
YAML
kubectl -n university describe namespace university
