# Without "ports", the master may use every port.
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
      podSelector:
        matchLabels:
          role: master
YAML
