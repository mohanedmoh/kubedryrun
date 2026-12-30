# Without a key, kubectl takes the name of the file, which is site.conf.
kubectl -n hotel create configmap settings --from-env-file=/opt/course/hotel/hotel.env
kubectl -n hotel create configmap web --from-file=/opt/course/hotel/site.conf
kubectl -n hotel patch deployment reception --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: nginx
        envFrom:
        - configMapRef:
            name: settings
        volumeMounts:
        - name: web
          mountPath: /etc/nginx/conf.d
      volumes:
      - name: web
        configMap:
          name: web
YAML
kubectl -n hotel rollout status deployment reception --timeout=60s
