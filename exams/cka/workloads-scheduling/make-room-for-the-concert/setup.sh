# The rehearsal comes first, so it gets the port
for name in rehearsal concert; do
  kubectl apply -f - <<YAML
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $name
spec:
  selector:
    matchLabels:
      app: $name
  template:
    metadata:
      labels:
        app: $name
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: httpd
        image: busybox:1.37
        command: [sh, -c, "mkdir /www && echo 'Welcome to the $name' > /www/index.html && exec httpd -f -p 7070 -h /www"]
        ports:
        - containerPort: 7070
          hostPort: 7070
YAML
  [[ $name == concert ]] || kubectl rollout status deployment rehearsal --timeout=90s
done
