# The role "office" still lets the clerk create Pods and start commands in them.
kubectl -n guildhall patch rolebinding old-team --type=json --patch='[{"op": "remove", "path": "/subjects/0"}]'
kubectl patch clusterrolebinding guildhall-audit --type=json --patch='[{"op": "remove", "path": "/subjects/0"}]'
