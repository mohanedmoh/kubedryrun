# The tourist stays out, but the connections in the namespace may still be without encryption.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: piazza
  namespace: piazza
spec:
  podSelector: {}
  ingress:
  - from:
    - podSelector: {}
YAML
