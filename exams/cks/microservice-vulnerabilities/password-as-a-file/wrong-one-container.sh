# The container "sync" still gets all values of the Secret with "envFrom".
kubectl -n pharmacy patch deployment orders --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/containers/0/env/1"},
  {"op": "add", "path": "/spec/template/spec/containers/0/volumeMounts",
   "value": [{"name": "db", "mountPath": "/etc/db", "readOnly": true}]},
  {"op": "add", "path": "/spec/template/spec/volumes",
   "value": [{"name": "db", "secret": {"secretName": "db", "defaultMode": 256}}]}]'
kubectl -n pharmacy rollout status deployment orders --timeout=60s
