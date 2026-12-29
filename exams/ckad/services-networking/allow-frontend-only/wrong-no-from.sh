# Without "from", every Pod may connect.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-ingress
  namespace: gallery
spec:
  podSelector:
    matchLabels:
      app: api
  ingress:
  - ports:
    - port: 80
YAML
