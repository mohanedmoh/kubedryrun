kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dogs
spec:
  replicas: 3
  selector:
    matchLabels:
      app: dogs
  template:
    metadata:
      labels:
        app: dogs
        size: big
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: dogs
        image: busybox:1.37
        command: [sh, -c, "[ -s /www/index.html ] || echo woof > /www/index.html; exec httpd -f -p 80 -h /www"]
        volumeMounts:
        - name: www
          mountPath: /www
      volumes:
      - name: www
        emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: dogs
spec:
  selector:
    app: dogs
  ports:
  - port: 80
YAML
kubectl rollout status deployment dogs --timeout=60s
pod=$(kubectl get pod -l app=dogs -o name | shuf -n 1)
kubectl exec "$pod" -- sh -c 'echo meow > /www/index.html'
