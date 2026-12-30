# A container starts with a dozen capabilities. This one gets another one on top.
kubectl -n tunnel patch deployment digger --patch '
spec:
  template:
    spec:
      containers:
      - name: digger
        securityContext:
          capabilities:
            add: [NET_ADMIN]
'
kubectl -n tunnel rollout status deployment digger --timeout=60s
