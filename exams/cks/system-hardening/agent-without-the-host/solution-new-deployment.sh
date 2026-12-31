kubectl -n lookout get deployment agent -o yaml | yq '
  del(.status, .metadata.uid, .metadata.resourceVersion) |
  .spec.template.spec |= (del(.hostNetwork, .hostPID, .hostIPC, .volumes, .containers[0].volumeMounts) |
    .containers[0].securityContext = {
      "privileged": false, "allowPrivilegeEscalation": false, "capabilities": {"drop": ["ALL"]}})' > agent.yaml
kubectl -n lookout delete deployment agent
kubectl apply -f agent.yaml
kubectl -n lookout rollout status deployment agent --timeout=60s
