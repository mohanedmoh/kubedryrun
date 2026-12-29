# One of six Pods is less than 20%, and the question asks for five in total.
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: map-canary
  namespace: metro
spec:
  selector:
    matchLabels:
      app: map
      track: canary
  template:
    metadata:
      labels:
        app: map
        track: canary
    spec:
      containers:
      - name: nginx
        image: nginx:1.29-alpine
YAML
kubectl -n metro rollout status deployment map-canary --timeout=60s
