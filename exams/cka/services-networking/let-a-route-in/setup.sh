kubectl create namespace stadium-entrance
kubectl create namespace stadium-office
kubectl apply -f - <<'YAML'
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: entrance
  namespace: stadium-entrance
spec:
  gatewayClassName: traefik
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    hostname: stadium.localhost
    allowedRoutes:
      namespaces:
        from: Selector
        selector:
          matchLabels:
            entrance: public
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: schedule
  namespace: stadium
spec:
  parentRefs:
  - name: entrance
    namespace: stadium-entrance
  hostnames: [stadium.localhost]
  rules:
  - backendRefs:
    - name: schedule
      namespace: stadium-office
      port: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: schedule
  namespace: stadium-office
spec:
  selector:
    matchLabels:
      app: schedule
  template:
    metadata:
      labels:
        app: schedule
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: httpd
        image: httpd:2.4-alpine
        command: [sh, -c, "echo 'Saturday, 15:00: Rovers against United' > htdocs/index.html && exec httpd-foreground"]
---
apiVersion: v1
kind: Service
metadata:
  name: schedule
  namespace: stadium-office
spec:
  selector:
    app: schedule
  ports:
  - port: 80
---
apiVersion: v1
kind: Service
metadata:
  name: salaries
  namespace: stadium-office
spec:
  selector:
    app: salaries
  ports:
  - port: 80
YAML
kubectl -n stadium-office rollout status deployment schedule --timeout=90s
