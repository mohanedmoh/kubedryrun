kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: beacon
  namespace: headland
spec:
  replicas: 2
  selector:
    matchLabels:
      app: beacon
  template:
    metadata:
      labels:
        app: beacon
    spec:
      terminationGracePeriodSeconds: 1
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - topologyKey: kubernetes.io/hostname
            labelSelector:
              matchLabels:
                app: beacon
      containers:
      - name: beacon
        image: nginx:1.28-alpine
YAML
kubectl -n headland wait deployment beacon --for=jsonpath='{.status.readyReplicas}'=1 --timeout=60s
