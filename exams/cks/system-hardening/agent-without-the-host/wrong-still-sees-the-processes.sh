# The network is its own, but hostPID and hostIPC are still there.
kubectl -n lookout patch deployment agent --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/hostNetwork"},
  {"op": "remove", "path": "/spec/template/spec/volumes"},
  {"op": "remove", "path": "/spec/template/spec/containers/0/volumeMounts"},
  {"op": "replace", "path": "/spec/template/spec/containers/0/securityContext",
   "value": {"allowPrivilegeEscalation": false, "capabilities": {"drop": ["ALL"]}}}]'
kubectl -n lookout rollout status deployment agent --timeout=60s
