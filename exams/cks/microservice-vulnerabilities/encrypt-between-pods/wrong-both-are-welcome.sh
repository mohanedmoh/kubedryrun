# This is what Istio does without a policy.
kubectl apply -f - <<'YAML'
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: piazza
spec:
  mtls:
    mode: PERMISSIVE
YAML
