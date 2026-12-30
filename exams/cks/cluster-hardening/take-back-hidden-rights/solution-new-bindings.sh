kubectl -n guildhall delete role office
kubectl -n guildhall delete rolebinding office old-team
kubectl delete clusterrolebinding guildhall-audit

kubectl -n guildhall create role look --verb=get,list,watch --resource=pods,pods/log
kubectl -n guildhall create rolebinding clerk --role=look --serviceaccount=guildhall:clerk
kubectl -n guildhall create rolebinding treasurer --clusterrole=edit --serviceaccount=guildhall:treasurer
kubectl create clusterrolebinding guildhall-treasurer --clusterrole=guildhall-audit --serviceaccount=guildhall:treasurer
