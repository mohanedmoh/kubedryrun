cat > /opt/course/marina/app.yaml <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ferries
spec:
  replicas: 2
  selector:
    matchLabels:
      app: ferries
  template:
    metadata:
      labels:
        app: ferries
    spec:
      containers:
      - name: nginx
        image: nginx:1.29-alpine
---
apiVersion: v1
kind: Service
metadata:
  name: ferries
spec:
  selector:
    app: ferries
  ports:
  - port: 80
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: ferries
spec:
  ingressClassName: nginx
  rules:
  - host: marina.localhost
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: ferries
            port:
              number: 80
YAML
kubectl -n marina apply -f /opt/course/marina/app.yaml
kubectl -n marina rollout status deployment ferries --timeout=60s
