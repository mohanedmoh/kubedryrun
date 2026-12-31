# The user system:anonymous can still read the namespace tollgate.
kubectl get rolebindings,clusterrolebindings -A -o wide | grep unauthenticated
kubectl delete clusterrolebinding tollgate-status
