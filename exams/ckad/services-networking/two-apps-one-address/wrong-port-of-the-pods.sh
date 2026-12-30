# The Ingress asks the Services, and they do not listen on the port of their Pods.
kubectl -n seaside create ingress seaside --class=nginx \
  --rule="seaside.localhost/rooms*=rooms:3000" \
  --rule="seaside.localhost/boats*=boats:3000"
