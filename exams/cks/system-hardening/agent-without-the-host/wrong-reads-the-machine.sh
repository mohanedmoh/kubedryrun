# The folder can only be read now, but it is still a folder of the machine.
kubectl -n lookout patch deployment agent --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/hostNetwork"},
  {"op": "remove", "path": "/spec/template/spec/hostPID"},
  {"op": "remove", "path": "/spec/template/spec/hostIPC"},
  {"op": "add", "path": "/spec/template/spec/containers/0/volumeMounts/0/readOnly", "value": true},
  {"op": "replace", "path": "/spec/template/spec/containers/0/securityContext",
   "value": {"allowPrivilegeEscalation": false, "capabilities": {"drop": ["ALL"]}}}]'
kubectl -n lookout rollout status deployment agent --timeout=60s
