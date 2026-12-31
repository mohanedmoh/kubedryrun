# The default class makes a new volume. The Pod starts, but the old file is not there.
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: photos
  namespace: attic
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
kubectl -n attic rollout status deployment album --timeout=60s
