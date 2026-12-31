# A claim that names no class gets the default one, which deletes its volumes.
kubectl apply -f - <<'YAML'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: pottery-keep
provisioner: rancher.io/local-path
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: glazes
  namespace: pottery
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
YAML
kubectl -n pottery rollout status deployment kiln --timeout=60s
