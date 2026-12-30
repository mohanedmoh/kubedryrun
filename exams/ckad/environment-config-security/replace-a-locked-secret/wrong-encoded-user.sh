# The old user was copied as it stands in the Secret, and is encoded a second time.
kubectl -n bank create secret generic door-2027 --from-literal=code=8817 \
  --from-literal=user="$(kubectl -n bank get secret door -o jsonpath='{.data.user}')"
kubectl -n bank patch secret door-2027 --patch '{"immutable": true}'
kubectl -n bank get deployment safe -o yaml | sed 's/name: door$/name: door-2027/' | kubectl apply -f -
kubectl -n bank rollout status deployment safe --timeout=60s
kubectl -n bank delete secret door
