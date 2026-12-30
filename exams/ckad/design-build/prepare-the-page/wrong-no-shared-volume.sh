# Without a volume, the file is gone as soon as the init container ends.
kubectl -n toyshop patch deployment window --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      initContainers:
      - name: page
        image: busybox:1.37
        command: [sh, -c, 'mkdir -p /usr/share/nginx/html && echo "Toys from $HOSTNAME" > /usr/share/nginx/html/index.html']
YAML
kubectl -n toyshop rollout status deployment window --timeout=60s
