mkdir -p /opt/course/attic/disk
echo "summer at the lake" > /opt/course/attic/disk/list.txt
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolume
metadata:
  name: attic-disk
spec:
  capacity:
    storage: 100Mi
  accessModes: [ReadWriteOnce]
  persistentVolumeReclaimPolicy: Retain
  storageClassName: attic
  hostPath:
    path: /opt/course/attic/disk
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: photos
spec:
  storageClassName: attic
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
kubectl wait pvc/photos --for=jsonpath='{.status.phase}'=Bound --timeout=60s
kubectl delete pvc photos
kubectl wait pv/attic-disk --for=jsonpath='{.status.phase}'=Released --timeout=60s
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: album
spec:
  selector:
    matchLabels:
      app: album
  template:
    metadata:
      labels:
        app: album
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: album
        image: busybox:1.37
        command: [sleep, infinity]
        volumeMounts:
        - name: photos
          mountPath: /photos
      volumes:
      - name: photos
        persistentVolumeClaim:
          claimName: photos
YAML
