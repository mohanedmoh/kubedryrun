# An emptyDir belongs to the Pod, so nothing arrives on the node.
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
  template:
    metadata:
      labels:
        app: guard
    spec:
      terminationGracePeriodSeconds: 1
      tolerations:
      - operator: Exists
      containers:
      - name: guard
        image: busybox:1.37
        command: [sh, -c, "hostname > /watch/guard; sleep infinity"]
        volumeMounts:
        - name: watch
          mountPath: /watch
      volumes:
      - name: watch
        emptyDir: {}
YAML
