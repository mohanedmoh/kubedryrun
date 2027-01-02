kubectl apply -f - <<'YAML'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: dyehouse-fast
provisioner: rancher.io/local-path
volumeBindingMode: WaitForFirstConsumer
YAML

kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: linen
  namespace: dyehouse
spec:
  storageClassName: dyehouse-fast
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
YAML
