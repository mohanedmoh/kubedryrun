# Without a name under "to", the grant opens the Service salaries as well.
kubectl label namespace stadium entrance=public
kubectl apply -f - <<'YAML'
apiVersion: gateway.networking.k8s.io/v1
kind: ReferenceGrant
metadata:
  name: schedule
  namespace: stadium-office
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: HTTPRoute
    namespace: stadium
  to:
  - group: ""
    kind: Service
YAML
