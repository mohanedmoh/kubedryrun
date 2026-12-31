# Without a rule for egress, nothing leaves the Pods, not even a question for a name.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: no-metadata
  namespace: outpost
spec:
  podSelector:
    matchExpressions:
    - {key: app, operator: NotIn, values: [agent]}
  policyTypes: [Egress]
YAML
