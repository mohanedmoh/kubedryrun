# Without the version in the selector, blue and green share the requests.
kubectl -n harbour get deployment ferry-blue -o yaml |
  sed 's/blue/green/; s/nginx:1.28-alpine/nginx:1.29-alpine/; /uid:/d; /resourceVersion:/d' |
  kubectl apply -f -
kubectl -n harbour rollout status deployment/ferry-green --timeout=60s
kubectl -n harbour set selector service ferry app=ferry
