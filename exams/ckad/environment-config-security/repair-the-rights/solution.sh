kubectl -n dairy logs deployment/cheese --tail=1 > /opt/course/dairy/error.txt
# The message names everything: the user, the verb, the resource and its API group
cat /opt/course/dairy/error.txt
kubectl -n dairy describe role,rolebinding cheese

# In the exam, kubectl edit does the same
kubectl -n dairy patch role cheese --type=json --patch '[{"op": "replace", "path": "/rules/0/apiGroups/0", "value": "apps"}]'
kubectl -n dairy patch rolebinding cheese --type=json --patch '[{"op": "replace", "path": "/subjects/0/name", "value": "cheese"}]'
kubectl auth can-i list deployments -n dairy --as=system:serviceaccount:dairy:cheese
