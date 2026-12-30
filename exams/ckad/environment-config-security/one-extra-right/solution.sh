kubectl -n tunnel logs deployment/digger
kubectl -n tunnel patch deployment digger --patch '
spec:
  template:
    spec:
      containers:
      - name: digger
        securityContext:
          capabilities:
            drop: [ALL]
            add: [NET_ADMIN]
'
kubectl -n tunnel rollout status deployment digger --timeout=60s
