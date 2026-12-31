# One volume in memory with a part for each directory
kubectl -n smithy patch deployment anvil --patch='
spec:
  template:
    spec:
      containers:
      - name: web
        securityContext:
          readOnlyRootFilesystem: true
          allowPrivilegeEscalation: false
        volumeMounts:
        - {name: writable, mountPath: /var/cache/nginx, subPath: cache}
        - {name: writable, mountPath: /var/run, subPath: run}
      - name: clock
        securityContext:
          readOnlyRootFilesystem: true
          runAsUser: 0
        volumeMounts:
        - {name: writable, mountPath: /data, subPath: data}
      volumes:
      - name: writable
        emptyDir:
          medium: Memory
'
kubectl -n smithy rollout status deployment anvil --timeout=60s
