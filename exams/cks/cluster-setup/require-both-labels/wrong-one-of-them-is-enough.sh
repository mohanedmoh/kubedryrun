# With a second dash there are two entries: every Pod of production, and every reader in citadel itself.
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
    - namespaceSelector:
        matchLabels:
          env: prod
    - podSelector:
        matchLabels:
          role: reader
    ports:
    - port: 5432
YAML
