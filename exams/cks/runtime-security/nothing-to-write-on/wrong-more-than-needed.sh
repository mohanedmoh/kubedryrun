# A volume over /etc/nginx makes the settings of the web server writable again.
kubectl -n smithy patch deployment anvil --patch='
spec:
  template:
    spec:
      initContainers:
      - name: copy
        image: nginx:1.29-alpine
        command: [cp, -r, /etc/nginx/., /settings]
        volumeMounts:
        - {name: settings, mountPath: /settings}
      containers:
      - name: web
        securityContext:
          readOnlyRootFilesystem: true
        volumeMounts:
        - {name: cache, mountPath: /var/cache/nginx}
        - {name: run, mountPath: /run}
        - {name: settings, mountPath: /etc/nginx}
      - name: clock
        securityContext:
          readOnlyRootFilesystem: true
        volumeMounts:
        - {name: data, mountPath: /data}
      volumes:
      - {name: cache, emptyDir: {}}
      - {name: run, emptyDir: {}}
      - {name: settings, emptyDir: {}}
      - {name: data, emptyDir: {}}
'
kubectl -n smithy rollout status deployment anvil --timeout=60s
