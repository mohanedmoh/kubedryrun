# Without the star, the path type is Exact, and only the path itself works.
kubectl -n seaside create ingress seaside --class=nginx \
  --rule="seaside.localhost/rooms=rooms:8080" \
  --rule="seaside.localhost/boats=boats:80"
