# kubectl -n dockyard get deployments -o yaml | grep -E '^    name:|privileged: true|hostPath|hostPID'
for deployment in bell crane depot winch; do
  kubectl -n dockyard patch deployment "$deployment" --patch='{"spec": {"replicas": 0}}'
done
