# "node(s) didn't have free ports for the requested pod ports"
kubectl -n orchestra describe pods -l app=concert

kubectl create priorityclass orchestra-concert --value=100000 --description="Concerts come before rehearsals"
kubectl -n orchestra patch deployment concert --patch '{"spec": {"template": {"spec": {"priorityClassName": "orchestra-concert"}}}}'

# The scheduler stops the Pod of the rehearsal, whose priority is 0
kubectl -n orchestra rollout status deployment concert --timeout=60s
kubectl -n orchestra get pods
