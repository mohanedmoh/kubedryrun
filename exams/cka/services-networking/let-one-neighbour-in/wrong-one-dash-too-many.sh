# With two items, one of the two is enough: every Pod of the cellar, or every master of the own namespace.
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
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: distillery-cellar
    - podSelector:
        matchLabels:
          role: master
    ports:
    - port: 80
YAML
