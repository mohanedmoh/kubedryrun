kubectl -n bank get secret door -o yaml |
  yq 'del(.metadata.uid, .metadata.resourceVersion, .metadata.annotations) | .metadata.name = "door-2027" | .stringData.code = "8817"' |
  kubectl create -f -
kubectl -n bank set env deployment safe --from=secret/door-2027 --prefix=DOOR_ --keys=user,code
kubectl -n bank rollout status deployment safe --timeout=60s
kubectl -n bank delete secret door
