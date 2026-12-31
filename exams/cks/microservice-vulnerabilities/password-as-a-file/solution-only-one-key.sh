kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders
  namespace: pharmacy
spec:
  selector:
    matchLabels:
      app: orders
  template:
    metadata:
      labels:
        app: orders
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox:1.37
        command: [sleep, infinity]
        env:
        - name: SHOP
          value: Station Road
        volumeMounts:
        - name: credentials
          mountPath: /etc/db
      - name: sync
        image: busybox:1.37
        command: [sleep, infinity]
      volumes:
      - name: credentials
        secret:
          secretName: db
          items:
          - key: password
            path: password
            mode: 0400
YAML
kubectl -n pharmacy rollout status deployment orders --timeout=60s
