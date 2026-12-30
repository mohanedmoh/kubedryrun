# The filesystem of the container "clock" can still be changed.
kubectl -n smithy patch deployment anvil --patch='
spec:
  template:
    spec:
      containers:
      - name: web
        securityContext:
          readOnlyRootFilesystem: true
        volumeMounts:
        - name: cache
          mountPath: /var/cache/nginx
        - name: run
          mountPath: /run
      volumes:
      - name: cache
        emptyDir: {}
      - name: run
        emptyDir: {}
'
kubectl -n smithy rollout status deployment anvil --timeout=60s
