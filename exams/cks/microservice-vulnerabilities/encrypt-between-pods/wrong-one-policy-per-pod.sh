# This closes the Pods of today, but not those that somebody creates tomorrow.
for name in fountain cafe; do
  kubectl apply -f - <<YAML
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: $name
  namespace: piazza
spec:
  selector:
    matchLabels:
      app: $name
  mtls:
    mode: STRICT
YAML
done
