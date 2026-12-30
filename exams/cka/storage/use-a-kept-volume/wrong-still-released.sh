# The volume still belongs to the old claim, so the new one waits forever.
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: photos
  namespace: attic
spec:
  storageClassName: attic
  volumeName: attic-disk
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
