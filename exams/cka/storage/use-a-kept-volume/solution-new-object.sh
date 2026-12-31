# With the policy "Retain", the files stay when the PersistentVolume is deleted.
kubectl get pv attic-disk -o yaml | yq 'del(.spec.claimRef, .status)' > volume.yaml
kubectl delete pv attic-disk
kubectl create -f volume.yaml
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
