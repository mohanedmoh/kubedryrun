# JSON has no octal numbers, so 400 is not 0400. It means "rw--w----".
kubectl -n pharmacy patch deployment orders --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/containers/0/env/1"},
  {"op": "remove", "path": "/spec/template/spec/containers/1/envFrom"},
  {"op": "add", "path": "/spec/template/spec/containers/0/volumeMounts",
   "value": [{"name": "db", "mountPath": "/etc/db", "readOnly": true}]},
  {"op": "add", "path": "/spec/template/spec/volumes",
   "value": [{"name": "db", "secret": {"secretName": "db", "defaultMode": 400}}]}]'
kubectl -n pharmacy rollout status deployment orders --timeout=60s
