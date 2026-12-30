kubectl label namespace citadel-clients env=prod
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-allow
  namespace: citadel
spec:
  podSelector:
    matchLabels:
      app: db
  policyTypes: [Ingress]
  ingress:
  - from:
    # One entry with two selectors: both must fit. Two entries would mean that one of them is enough
    - namespaceSelector:
        matchLabels:
          env: prod
      podSelector:
        matchLabels:
          role: reader
    ports:
    - port: 5432
YAML
