# Since Kubernetes 1.29 an init container with "restartPolicy: Always" is a sidecar.
kubectl -n bakery patch deployment oven --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      volumes:
      - name: logs
        emptyDir: {}
      initContainers:
      - name: log
        image: busybox:1.37
        restartPolicy: Always
        command: [sh, -c, "touch /var/log/oven/oven.log; tail -n +1 -F /var/log/oven/oven.log"]
        volumeMounts:
        - name: logs
          mountPath: /var/log/oven
      containers:
      - name: oven
        volumeMounts:
        - name: logs
          mountPath: /var/log/oven
YAML
