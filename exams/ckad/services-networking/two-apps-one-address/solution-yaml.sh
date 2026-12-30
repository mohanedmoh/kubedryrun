kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: seaside
  namespace: seaside
spec:
  ingressClassName: nginx
  rules:
  - host: seaside.localhost
    http:
      paths:
      - path: /rooms
        pathType: Prefix
        backend:
          service:
            name: rooms
            port:
              number: 8080
      - path: /boats
        pathType: Prefix
        backend:
          service:
            name: boats
            port:
              number: 80
YAML
