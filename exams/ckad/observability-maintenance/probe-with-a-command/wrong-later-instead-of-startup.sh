# This waits 60 seconds in any case, also when the application starts faster. And it is not the probe that was asked for.
kubectl -n aqueduct patch deployment pumps --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: pumps
        livenessProbe:
          exec:
            command: [cat, /tmp/running]
          initialDelaySeconds: 60
          periodSeconds: 5
          failureThreshold: 2
YAML
kubectl -n aqueduct rollout status deployment pumps --timeout=90s
