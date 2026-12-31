# What may it do, and where does that come from?
kubectl auth can-i --list --as=system:serviceaccount:guildhall:clerk -n guildhall
kubectl get rolebindings,clusterrolebindings -A -o wide | grep guildhall/clerk

# Nobody else uses this role, so it can lose the rights itself. "kubectl edit" does the same
kubectl apply -f - <<'YAML'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: office
  namespace: guildhall
rules:
- apiGroups: [""]
  resources: [pods]
  verbs: [get, list, watch]
- apiGroups: [""]
  resources: [pods/log]
  verbs: [get]
YAML
# These two also belong to the treasurer, so only the clerk leaves them. It is the first of the subjects
kubectl -n guildhall patch rolebinding old-team --type=json --patch='[{"op": "remove", "path": "/subjects/0"}]'
kubectl patch clusterrolebinding guildhall-audit --type=json --patch='[{"op": "remove", "path": "/subjects/0"}]'

kubectl auth can-i --list --as=system:serviceaccount:guildhall:clerk -n guildhall
