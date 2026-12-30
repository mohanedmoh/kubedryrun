# With the type Pod, the maximum counts for all containers of a Pod together, and there are no default values.
kubectl -n university create quota campus --hard=requests.cpu=1,requests.memory=1Gi,pods=5
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: LimitRange
metadata:
  name: room
  namespace: university
spec:
  limits:
  - type: Pod
    max: {memory: 256Mi}
YAML
