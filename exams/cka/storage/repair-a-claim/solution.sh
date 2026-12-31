# A claim gets a volume that has its class, its access mode and enough space. Here the class is the only thing that fits
kubectl get pv windmill-grain
kubectl -n windmill get pvc grain -o yaml
# These fields of a claim cannot be changed, so it has to be made again
kubectl -n windmill delete pvc grain
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: grain
  namespace: windmill
spec:
  storageClassName: windmill
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
kubectl -n windmill rollout status deployment mill --timeout=60s
