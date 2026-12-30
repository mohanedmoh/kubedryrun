# "kubectl get services" does not show the port of the host that kitchen has.
kubectl -n fortress patch service well --patch='{"spec": {"type": "ClusterIP"}}'
