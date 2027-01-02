kubectl annotate storageclass standard storageclass.kubernetes.io/is-default-class=false --overwrite

kubectl apply -f - <<'YAML'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: dyehouse-fast
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"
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
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
YAML
