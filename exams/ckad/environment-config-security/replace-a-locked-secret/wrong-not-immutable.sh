# kubectl create secret has no option for it. It has to be added afterwards.
kubectl -n bank create secret generic door-2027 --from-literal=user=marguerite --from-literal=code=8817
kubectl -n bank get deployment safe -o yaml | sed 's/name: door$/name: door-2027/' | kubectl apply -f -
kubectl -n bank rollout status deployment safe --timeout=60s
kubectl -n bank delete secret door
