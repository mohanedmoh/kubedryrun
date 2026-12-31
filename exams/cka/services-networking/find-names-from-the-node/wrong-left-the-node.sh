# The name is found, but the Pod no longer sees the traffic of the node.
kubectl -n monastery patch deployment scribe --patch '{"spec": {"template": {"spec": {"hostNetwork": false}}}}'
kubectl -n monastery rollout status deployment scribe --timeout=60s
