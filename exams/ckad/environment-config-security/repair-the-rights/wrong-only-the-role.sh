# The Role is right now, but the RoleBinding still gives it to somebody else.
kubectl -n dairy logs deployment/cheese --tail=1 > /opt/course/dairy/error.txt
kubectl -n dairy patch role cheese --type=json --patch '[{"op": "replace", "path": "/rules/0/apiGroups/0", "value": "apps"}]'
