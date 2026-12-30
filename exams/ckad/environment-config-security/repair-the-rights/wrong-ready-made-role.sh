# The ClusterRole view allows a lot more than to list Deployments.
kubectl -n dairy logs deployment/cheese --tail=1 > /opt/course/dairy/error.txt
kubectl -n dairy delete rolebinding cheese
kubectl -n dairy create rolebinding cheese --clusterrole=view --serviceaccount=dairy:cheese
