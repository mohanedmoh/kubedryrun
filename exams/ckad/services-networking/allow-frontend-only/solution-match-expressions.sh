kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-ingress
  namespace: gallery
spec:
  podSelector:
    matchExpressions:
    - {key: app, operator: In, values: [api]}
  ingress:
  - from:
    - podSelector:
        matchExpressions:
        - {key: app, operator: In, values: [frontend]}
    ports:
    - protocol: TCP
      port: 80
YAML
