# The sidecar refuses the tourist, but only after it has read the request without encryption.
kubectl apply -f - <<'YAML'
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: piazza
  namespace: piazza
spec:
  rules:
  - from:
    - source:
        namespaces: [piazza]
YAML
