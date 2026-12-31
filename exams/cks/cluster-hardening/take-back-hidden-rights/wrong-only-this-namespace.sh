# "kubectl get rolebindings" does not show the ClusterRoleBinding. The clerk still reads the Secrets of all namespaces.
kubectl -n guildhall delete role office
kubectl -n guildhall create role office --verb=get,list,watch --resource=pods,pods/log
kubectl -n guildhall patch rolebinding old-team --type=json --patch='[{"op": "remove", "path": "/subjects/0"}]'
