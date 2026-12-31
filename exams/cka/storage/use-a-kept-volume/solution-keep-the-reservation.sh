# Without the uid, the volume waits for any claim with this name, and nobody else can take it.
kubectl patch pv attic-disk --type=merge --patch '{"spec": {"claimRef": {"uid": null, "resourceVersion": null}}}'
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: photos
  namespace: attic
spec:
  storageClassName: attic
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
kubectl -n attic rollout status deployment album --timeout=60s
