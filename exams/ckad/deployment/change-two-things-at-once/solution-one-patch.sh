# Changes that are made in one step are one rollout as well
kubectl -n laundry patch deployment machines --patch-file=/dev/stdin <<'YAML'
metadata:
  annotations:
    kubernetes.io/change-cause: the wool program
spec:
  template:
    spec:
      containers:
      - name: nginx
        image: nginx:1.29-alpine
        env:
        - name: PROGRAM
          value: wool
YAML
kubectl -n laundry rollout status deployment machines --timeout=60s
