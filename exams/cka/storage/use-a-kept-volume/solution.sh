# The volume is "Released": it still remembers the claim that is gone. The new claim is another one, although it has the same name.
kubectl get pv attic-disk
kubectl patch pv attic-disk --type=json --patch '[{"op": "remove", "path": "/spec/claimRef"}]'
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
kubectl -n attic rollout status deployment album --timeout=60s
