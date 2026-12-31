# Without the volumes, "kubectl logs" shows which file nginx cannot write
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
      - name: clock
        securityContext:
          readOnlyRootFilesystem: true
        volumeMounts:
        - name: data
          mountPath: /data
      volumes:
      - name: cache
        emptyDir: {}
      - name: run
        emptyDir: {}
      - name: data
        emptyDir: {}
'
kubectl -n smithy rollout status deployment anvil --timeout=60s
