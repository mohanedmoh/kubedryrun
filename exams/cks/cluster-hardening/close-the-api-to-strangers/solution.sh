kubectl get rolebindings,clusterrolebindings -A -o json | jq -r '.items[]
  | select(any(.subjects[]?; .name == "system:anonymous" or .name == "system:unauthenticated"))
  | "\(.kind) \(.metadata.namespace // "") \(.metadata.name): \([.subjects[].name] | join(", "))"'

kubectl delete clusterrolebinding tollgate-status
# This one is also for the developers, so only the second of its subjects has to go
kubectl -n tollgate patch rolebinding readers --type=json --patch='[{"op": "remove", "path": "/subjects/1"}]'

curl -k https://127.0.0.1:6443/api/v1/nodes
