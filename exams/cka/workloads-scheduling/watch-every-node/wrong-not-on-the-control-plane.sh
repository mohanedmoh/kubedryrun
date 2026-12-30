# The control plane has a taint, and this DaemonSet does not tolerate it.
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: guard
  namespace: watchtower
spec:
  selector:
    matchLabels:
      app: guard
  updateStrategy:
    type: OnDelete
  template:
    metadata:
      labels:
        app: guard
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: guard
        image: busybox:1.37
        command: [sh, -c, "hostname > /watch/guard; sleep infinity"]
        volumeMounts:
        - name: watch
          mountPath: /watch
      volumes:
      - name: watch
        hostPath:
          path: /var/lib/watchtower
YAML
