kubectl get storageclass standard -o yaml |
  yq '.metadata = {"name": "pottery-keep"} | .reclaimPolicy = "Retain"' |
  kubectl create -f -
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: glazes
  namespace: pottery
spec:
  storageClassName: pottery-keep
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
YAML
kubectl -n pottery rollout status deployment kiln --timeout=60s
