# The access mode does not fit either.
kubectl -n windmill delete pvc grain
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: grain
  namespace: windmill
spec:
  storageClassName: windmill
  accessModes: [ReadWriteMany]
  resources:
    requests:
      storage: 100Mi
YAML
