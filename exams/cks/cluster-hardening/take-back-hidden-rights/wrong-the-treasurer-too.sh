# The clerk is right now, but the treasurer has lost its rights with the two bindings.
kubectl -n guildhall delete rolebinding old-team
kubectl delete clusterrolebinding guildhall-audit
kubectl -n guildhall delete role office
kubectl -n guildhall create role office --verb=get,list,watch --resource=pods,pods/log
