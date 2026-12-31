# The cafe, and every Pod that comes later, still accepts everything.
kubectl apply -f - <<'YAML'
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: fountain
  namespace: piazza
spec:
  selector:
    matchLabels:
      app: fountain
  mtls:
    mode: STRICT
YAML
