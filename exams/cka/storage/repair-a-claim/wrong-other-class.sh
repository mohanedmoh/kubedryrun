# The default class makes a new volume. The Pod starts, but its file is not there.
kubectl -n windmill delete pvc grain
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: grain
  namespace: windmill
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
YAML
kubectl -n windmill rollout status deployment mill --timeout=60s
