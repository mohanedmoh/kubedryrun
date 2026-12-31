kubectl get rolebindings,clusterrolebindings -A -o wide | grep -E 'anonymous|unauthenticated'
kubectl delete clusterrolebinding tollgate-status
kubectl delete clusterrole tollgate-status
kubectl -n tollgate delete rolebinding readers
kubectl -n tollgate create rolebinding readers --clusterrole=view --group=tollgate-developers
