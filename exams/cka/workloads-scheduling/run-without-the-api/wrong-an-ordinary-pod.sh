# It runs on the right machine, but only the API server can start it again.
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl -n signalbox run "beacon-$node" --image=nginx:1.29-alpine --port=80 --dry-run=client -o yaml |
  node=$node yq '.spec.nodeName = strenv(node) | .spec.containers[0].livenessProbe.httpGet = {"path": "/", "port": 80}' |
  kubectl apply -f -
