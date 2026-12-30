kubectl -n dairy logs deployment/cheese > /opt/course/dairy/error.txt
kubectl -n dairy delete role,rolebinding cheese
kubectl -n dairy create role cheese --verb=list --resource=deployments.apps
kubectl -n dairy create rolebinding cheese --role=cheese --serviceaccount=dairy:cheese
