kubectl -n clinic patch deployment portal --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: portal
        readinessProbe:
          httpGet: {path: /ready, port: http}
          periodSeconds: 5
        livenessProbe:
          httpGet: {path: /alive, port: http}
          periodSeconds: 10
          initialDelaySeconds: 15
YAML
