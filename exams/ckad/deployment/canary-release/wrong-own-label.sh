# kubectl create gives the Pods the label app=map-canary, and the Service does not look for that.
kubectl -n metro create deployment map-canary --image=nginx:1.29-alpine
kubectl -n metro scale deployment map-stable --replicas=4
kubectl -n metro rollout status deployment map-canary --timeout=60s
