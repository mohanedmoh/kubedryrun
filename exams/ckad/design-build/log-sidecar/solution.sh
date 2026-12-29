kubectl -n bakery patch deployment oven --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      volumes:
      - name: logs
        emptyDir: {}
      containers:
      - name: oven
        volumeMounts:
        - name: logs
          mountPath: /var/log/oven
      - name: log
        image: busybox:1.37
        command: [tail, -n, "+1", -F, /var/log/oven/oven.log]
        volumeMounts:
        - name: logs
          mountPath: /var/log/oven
YAML
