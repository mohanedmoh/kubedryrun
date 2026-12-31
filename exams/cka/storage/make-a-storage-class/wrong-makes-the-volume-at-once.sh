# Without a volumeBindingMode, the volume is made before anybody knows on which node the Pod runs.
kubectl apply -f - <<'YAML'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: pottery-keep
provisioner: rancher.io/local-path
reclaimPolicy: Retain
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: glazes
  namespace: pottery
spec:
  storageClassName: pottery-keep
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
YAML
