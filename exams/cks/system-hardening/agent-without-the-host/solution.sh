# "kubectl edit deployment agent" does the same
kubectl -n lookout patch deployment agent --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/hostNetwork"},
  {"op": "remove", "path": "/spec/template/spec/hostPID"},
  {"op": "remove", "path": "/spec/template/spec/hostIPC"},
  {"op": "remove", "path": "/spec/template/spec/volumes"},
  {"op": "remove", "path": "/spec/template/spec/containers/0/volumeMounts"},
  {"op": "replace", "path": "/spec/template/spec/containers/0/securityContext",
   "value": {"allowPrivilegeEscalation": false, "capabilities": {"drop": ["ALL"]}}}]'
kubectl -n lookout rollout status deployment agent --timeout=60s
# The Service needs a moment to find the new Pod
until kubectl -n lookout exec deployment/desk -- wget -qO- -T 2 http://agent:9376; do sleep 1; done
