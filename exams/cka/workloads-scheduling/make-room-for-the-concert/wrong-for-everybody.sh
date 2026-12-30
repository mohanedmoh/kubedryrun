# As the default, the class also counts for the next Pod of the rehearsal.
kubectl create priorityclass orchestra-concert --value=100000 --global-default
kubectl -n orchestra patch deployment concert --patch '{"spec": {"template": {"spec": {"priorityClassName": "orchestra-concert"}}}}'
