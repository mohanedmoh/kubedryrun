# Kubernetes can tell the container the name of its Pod
kubectl -n toyshop patch deployment window --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      initContainers:
      - name: page
        image: busybox:1.37
        command: [sh, -c, 'echo "Toys from $(POD)" > /usr/share/nginx/html/index.html']
        env:
        - name: POD
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
        volumeMounts:
        - name: html
          mountPath: /usr/share/nginx/html
      containers:
      - name: nginx
        volumeMounts:
        - name: html
          mountPath: /usr/share/nginx/html
      volumes:
      - name: html
        emptyDir: {}
YAML
kubectl -n toyshop rollout status deployment window --timeout=60s
