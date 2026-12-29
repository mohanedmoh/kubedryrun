# Without the volume, the second container cannot see the file.
kubectl -n bakery patch deployment oven --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: log
        image: busybox:1.37
        command: [sh, -c, "while true; do echo one more bread is ready; sleep 2; done"]
YAML
