# In a container, HOSTNAME is the name of the Pod
kubectl -n toyshop patch deployment window --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      initContainers:
      - name: page
        image: busybox:1.37
        command:
        - sh
        - -c
        - echo "Toys from $HOSTNAME" > /page/index.html
        volumeMounts:
        - name: page
          mountPath: /page
      containers:
      - name: nginx
        volumeMounts:
        - name: page
          mountPath: /usr/share/nginx/html
      volumes:
      - name: page
        emptyDir: {}
YAML
kubectl -n toyshop rollout status deployment window --timeout=60s
