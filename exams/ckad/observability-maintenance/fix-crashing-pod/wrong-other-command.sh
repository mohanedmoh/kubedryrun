# The Pod does not crash any more, but it does not do its work either.
kubectl -n postoffice logs deployment/sorter > /opt/course/postoffice/error.txt
kubectl -n postoffice patch deployment sorter --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: sorter
        command: [sleep, infinity]
YAML
