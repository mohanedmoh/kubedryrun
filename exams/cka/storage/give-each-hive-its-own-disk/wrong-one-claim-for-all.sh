kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: comb
  namespace: apiary
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: hive
  namespace: apiary
spec:
  serviceName: hives
  replicas: 2
  selector:
    matchLabels:
      app: hive
  template:
    metadata:
      labels:
        app: hive
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: hive
        image: busybox:1.37
        command: [sh, -c, echo "$HOSTNAME" > /comb/owner.txt && exec sleep infinity]
        volumeMounts:
        - name: comb
          mountPath: /comb
      volumes:
      - name: comb
        persistentVolumeClaim:
          claimName: comb
YAML
kubectl -n apiary rollout status statefulset hive --timeout=90s
