kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Namespace
metadata:
  name: island
---
apiVersion: v1
kind: Pod
metadata:
  name: hut
  namespace: island
  labels:
    view: sea
spec:
  containers:
  - name: roof
    image: nginx:1.29-alpine
    ports:
    - containerPort: 80
    env:
    - name: TIDE
      value: low
YAML
kubectl -n island wait pod/hut --for=condition=Ready --timeout=60s
