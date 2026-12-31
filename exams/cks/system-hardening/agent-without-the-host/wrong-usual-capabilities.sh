# Without "privileged", a container still has the capabilities that the runtime gives to all of them.
kubectl -n lookout patch deployment agent --type=json --patch='[
  {"op": "remove", "path": "/spec/template/spec/hostNetwork"},
  {"op": "remove", "path": "/spec/template/spec/hostPID"},
  {"op": "remove", "path": "/spec/template/spec/hostIPC"},
  {"op": "remove", "path": "/spec/template/spec/volumes"},
  {"op": "remove", "path": "/spec/template/spec/containers/0/volumeMounts"},
  {"op": "remove", "path": "/spec/template/spec/containers/0/securityContext"}]'
kubectl -n lookout rollout status deployment agent --timeout=60s
