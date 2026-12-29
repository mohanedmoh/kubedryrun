# With the pages swapped, Kubernetes restarts a container that is only busy.
kubectl -n clinic patch deployment portal --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: portal
        readinessProbe:
          httpGet: {path: /alive, port: 80}
          periodSeconds: 5
        livenessProbe:
          httpGet: {path: /ready, port: 80}
          periodSeconds: 10
          initialDelaySeconds: 15
YAML
