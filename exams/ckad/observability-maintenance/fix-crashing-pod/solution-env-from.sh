kubectl -n postoffice logs -l app=sorter > /opt/course/postoffice/error.txt
kubectl -n postoffice patch deployment sorter --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: sorter
        envFrom:
        - configMapRef:
            name: sorter-settings
YAML
