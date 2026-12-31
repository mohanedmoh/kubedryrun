# The permission has to come from the namespace of the Service.
kubectl label namespace stadium entrance=public
kubectl apply -f - <<'YAML'
apiVersion: gateway.networking.k8s.io/v1
kind: ReferenceGrant
metadata:
  name: schedule
  namespace: stadium
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: HTTPRoute
    namespace: stadium
  to:
  - group: ""
    kind: Service
    name: schedule
YAML
