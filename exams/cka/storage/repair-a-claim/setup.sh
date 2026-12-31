mkdir -p /opt/course/windmill/grain
echo "40 sacks of rye" > /opt/course/windmill/grain/list.txt
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolume
metadata:
  name: windmill-grain
spec:
  storageClassName: windmill
  capacity:
    storage: 100Mi
  accessModes: [ReadWriteOnce]
  persistentVolumeReclaimPolicy: Retain
  hostPath:
    path: /opt/course/windmill/grain
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: grain
spec:
  storageClassName: windmill
  accessModes: [ReadWriteMany]
  resources:
    requests:
      storage: 200Mi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mill
spec:
  selector:
    matchLabels:
      app: mill
  template:
    metadata:
      labels:
        app: mill
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: mill
        image: busybox:1.37
        command: [sleep, infinity]
        volumeMounts:
        - name: grain
          mountPath: /grain
      volumes:
      - name: grain
        persistentVolumeClaim:
          claimName: grain
YAML
