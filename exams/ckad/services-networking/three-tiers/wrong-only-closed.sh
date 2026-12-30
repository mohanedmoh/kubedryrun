# Everything is blocked now, also what the applications need.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: deny-all
  namespace: circus
spec:
  podSelector: {}
  policyTypes: [Ingress]
YAML
