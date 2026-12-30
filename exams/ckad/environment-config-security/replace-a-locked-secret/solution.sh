user=$(kubectl -n bank get secret door -o jsonpath='{.data.user}' | base64 -d)
kubectl apply -f - <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: door-2027
  namespace: bank
stringData:
  user: $user
  code: "8817"
immutable: true
YAML
# In the exam, kubectl edit does the same
kubectl -n bank get deployment safe -o yaml | sed 's/name: door$/name: door-2027/' | kubectl apply -f -
kubectl -n bank rollout status deployment safe --timeout=60s
kubectl -n bank delete secret door
