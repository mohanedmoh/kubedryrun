until kubectl exec engineer -- wget -qO- -T2 http://tanks; do sleep 0.5; done

system() { kubectl -n kube-system "$@"; }
system get configmap kube-proxy -o yaml | sed 's/^    mode: .*/    mode: iptable/' | system replace -f -
system delete pod -l k8s-app=kube-proxy --wait
until (($(system get pod -l k8s-app=kube-proxy -o json |
  jq '[.items[].status.containerStatuses[]? | select(.restartCount > 0 and (.ready | not))] | length') == 2)); do sleep 0.5; done

kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pumps
spec:
  selector:
    matchLabels:
      app: pumps
  template:
    metadata:
      labels:
        app: pumps
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: httpd
        image: busybox:1.37
        command: [sh, -c, "mkdir /www && echo 'The pumps are running' > /www/index.html && exec httpd -f -p 80 -h /www"]
---
apiVersion: v1
kind: Service
metadata:
  name: pumps
spec:
  selector:
    app: pumps
  ports:
  - port: 80
YAML
kubectl rollout status deployment pumps --timeout=90s
