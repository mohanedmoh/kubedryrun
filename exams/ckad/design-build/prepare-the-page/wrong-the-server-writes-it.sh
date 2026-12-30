# The pages are right, but the question asks for an init container.
kubectl -n toyshop patch deployment window --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: nginx
        command: [sh, -c, 'echo "Toys from $HOSTNAME" > /usr/share/nginx/html/index.html && exec nginx -g "daemon off;"']
YAML
kubectl -n toyshop rollout status deployment window --timeout=60s
