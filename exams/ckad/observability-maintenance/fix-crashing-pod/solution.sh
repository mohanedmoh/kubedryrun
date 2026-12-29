kubectl -n postoffice logs deployment/sorter > /opt/course/postoffice/error.txt
kubectl -n postoffice patch deployment sorter --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: sorter
        env:
        - name: REGION
          valueFrom:
            configMapKeyRef:
              name: sorter-settings
              key: REGION
YAML
