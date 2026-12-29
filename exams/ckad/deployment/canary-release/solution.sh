kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: map-canary
  namespace: metro
spec:
  replicas: 1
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
kubectl -n metro scale deployment map-stable --replicas=4
kubectl -n metro rollout status deployment map-canary --timeout=60s
