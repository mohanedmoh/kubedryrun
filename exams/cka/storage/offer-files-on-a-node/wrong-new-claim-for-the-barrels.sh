# A class that keeps its volumes only counts for new claims. The data of the old one is gone.
kubectl apply -f - <<'YAML'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: vineyard-keep
provisioner: rancher.io/local-path
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
YAML
kubectl -n vineyard scale deployment cellar --replicas=0
kubectl -n vineyard delete pvc barrels
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: barrels
  namespace: vineyard
spec:
  storageClassName: vineyard-keep
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
YAML
kubectl -n vineyard scale deployment cellar --replicas=1
kubectl -n vineyard rollout status deployment cellar --timeout=60s
