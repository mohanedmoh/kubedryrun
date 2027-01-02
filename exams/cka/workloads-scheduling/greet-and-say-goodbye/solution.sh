kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: usher
  namespace: playhouse
spec:
  containers:
  - name: usher
    image: nginx:1.28-alpine
    lifecycle:
      postStart:
        exec:
          command: [sh, -c, echo open > /usr/share/nginx/html/door.txt]
      preStop:
        exec:
          command: [nginx, -s, quit]
YAML
kubectl -n playhouse wait pod usher --for=condition=Ready --timeout=60s
