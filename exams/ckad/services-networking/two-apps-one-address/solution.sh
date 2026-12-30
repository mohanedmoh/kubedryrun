# The star at the end means "everything below", which is the path type Prefix
kubectl -n seaside create ingress seaside --class=nginx \
  --rule="seaside.localhost/rooms*=rooms:8080" \
  --rule="seaside.localhost/boats*=boats:80"
