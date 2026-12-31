# An empty selector fits every namespace, also the one of the partners.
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
    - namespaceSelector: {}
      podSelector:
        matchLabels:
          role: reader
    ports:
    - port: 5432
YAML
