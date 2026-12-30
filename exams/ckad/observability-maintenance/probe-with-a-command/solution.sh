# 12 tries with 5 seconds in between are 60 seconds
kubectl -n aqueduct patch deployment pumps --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: pumps
        livenessProbe:
          exec:
            command: [cat, /tmp/running]
          periodSeconds: 5
          failureThreshold: 2
        startupProbe:
          exec:
            command: [cat, /tmp/running]
          periodSeconds: 5
          failureThreshold: 12
YAML
kubectl -n aqueduct rollout status deployment pumps --timeout=90s
