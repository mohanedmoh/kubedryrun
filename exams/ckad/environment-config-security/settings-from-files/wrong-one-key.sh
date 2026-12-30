# With --from-file, the ConfigMap has a single key named hotel.env, and the container gets no variable FLOORS.
kubectl -n hotel create configmap settings --from-file=/opt/course/hotel/hotel.env
kubectl -n hotel create configmap web --from-file=default.conf=/opt/course/hotel/site.conf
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
