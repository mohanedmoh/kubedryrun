kubectl -n hotel create configmap settings --from-env-file=/opt/course/hotel/hotel.env
kubectl -n hotel create configmap web --from-file=default.conf=/opt/course/hotel/site.conf
kubectl -n hotel set env deployment reception --from=configmap/settings
kubectl -n hotel patch deployment reception --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: nginx
        volumeMounts:
        - name: web
          mountPath: /etc/nginx/conf.d/default.conf
          subPath: default.conf
      volumes:
      - name: web
        configMap:
          name: web
YAML
kubectl -n hotel rollout status deployment reception --timeout=60s
