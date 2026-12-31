# Without a selector, the policy counts for all Pods in its namespace, and for those that come later
kubectl apply -f - <<'YAML'
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: piazza
spec:
  mtls:
    mode: STRICT
YAML

# After a few seconds, the first one fails and the second one works
kubectl -n piazza-outside exec tourist -- wget -qO- -T3 http://fountain.piazza || true
kubectl -n piazza exec cafe -c cafe -- wget -qO- -T3 http://fountain
