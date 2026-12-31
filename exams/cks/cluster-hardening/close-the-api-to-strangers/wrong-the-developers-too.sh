# The binding "readers" was also for the developers. Now they have no rights any more.
kubectl delete clusterrolebinding tollgate-status
kubectl -n tollgate delete rolebinding readers
