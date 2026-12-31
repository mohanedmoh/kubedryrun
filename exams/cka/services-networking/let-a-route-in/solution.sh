# Accepted is False because of NotAllowedByListeners, and ResolvedRefs because of RefNotPermitted
kubectl -n stadium describe httproute schedule

# The Gateway asks for a label on the namespace
kubectl -n stadium-entrance get gateway entrance -o yaml
kubectl label namespace stadium entrance=public

# A Service of another namespace needs a permission there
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
    name: schedule
YAML
