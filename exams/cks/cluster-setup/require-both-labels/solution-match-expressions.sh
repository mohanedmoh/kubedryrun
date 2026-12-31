kubectl label namespace citadel-clients env=prod
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-allow
  namespace: citadel
spec:
  podSelector:
    matchExpressions:
    - {key: app, operator: In, values: [db]}
  ingress:
  - from:
    - namespaceSelector:
        matchExpressions:
        - {key: env, operator: In, values: [prod]}
      podSelector:
        matchExpressions:
        - {key: role, operator: In, values: [reader]}
    ports:
    - protocol: TCP
      port: 5432
YAML
