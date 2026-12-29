kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Service
metadata:
  name: tickets
  namespace: museum
spec:
  selector:
    app: tickets
  ports:
  - name: web
    port: 8080
    targetPort: 80
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: tickets
  namespace: museum
spec:
  ingressClassName: nginx
  rules:
  - host: museum.localhost
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: tickets
            port:
              name: web
YAML
