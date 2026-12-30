ssh worker sudo tee /etc/kubelet.d/web.yaml <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: beacon
  namespace: signalbox
spec:
  containers:
  - name: web
    image: nginx:1.29-alpine
    ports:
    - name: http
      containerPort: 80
    livenessProbe:
      httpGet:
        path: /
        port: http
YAML
