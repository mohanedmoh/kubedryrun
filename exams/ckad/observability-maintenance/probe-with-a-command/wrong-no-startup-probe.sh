# Kubernetes restarts the container after ten seconds, so the application never gets to its end.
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
YAML
kubectl -n aqueduct rollout status deployment pumps --timeout=90s
