# There is no kubectl create daemonset. The YAML of a Deployment is a good start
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
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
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
          type: DirectoryOrCreate
YAML
kubectl -n watchtower get pods -o wide
