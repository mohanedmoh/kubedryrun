kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: recipes
  namespace: distillery
spec:
  podSelector:
    matchLabels:
      app: recipes
  policyTypes: [Ingress]
  ingress:
  - from:
    # One item with two selectors: both must be true
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: distillery-cellar
      podSelector:
        matchLabels:
          role: master
    ports:
    - port: 80
YAML
