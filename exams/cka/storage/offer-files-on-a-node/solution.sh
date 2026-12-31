# The column VOLUME has the name of the volume
kubectl -n vineyard get pvc
volume=$(kubectl -n vineyard get pvc barrels -o jsonpath='{.spec.volumeName}')
kubectl patch pv "$volume" --patch '{"spec": {"persistentVolumeReclaimPolicy": "Retain"}}'

kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolume
metadata:
  name: vineyard-labels
spec:
  storageClassName: vineyard
  capacity:
    storage: 100Mi
  accessModes: [ReadWriteOnce]
  hostPath:
    path: /opt/course/vineyard/labels
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: labels
  namespace: vineyard
spec:
  storageClassName: vineyard
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
kubectl -n vineyard rollout status deployment press --timeout=60s
