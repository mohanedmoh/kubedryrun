# "kubectl edit deployment orders" does the same. The variable is the second one of the container "web"
kubectl -n pharmacy patch deployment orders --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/containers/0/env/1"},
  {"op": "remove", "path": "/spec/template/spec/containers/1/envFrom"},
  {"op": "add", "path": "/spec/template/spec/containers/0/volumeMounts",
   "value": [{"name": "db", "mountPath": "/etc/db", "readOnly": true}]},
  {"op": "add", "path": "/spec/template/spec/volumes",
   "value": [{"name": "db", "secret": {"secretName": "db", "defaultMode": 256}}]}]'
# JSON has no octal numbers: 0400 is 256. In YAML, "defaultMode: 0400" is right
kubectl -n pharmacy rollout status deployment orders --timeout=60s
kubectl -n pharmacy exec deployment/orders -c web -- ls -lL /etc/db
