# A privileged container has every capability, and access to the devices of the node.
kubectl -n tunnel patch deployment digger --patch '
spec:
  template:
    spec:
      containers:
      - name: digger
        securityContext:
          privileged: true
'
kubectl -n tunnel rollout status deployment digger --timeout=60s
