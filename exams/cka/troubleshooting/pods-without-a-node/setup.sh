sed -i 's|--kubeconfig=/etc/kubernetes/scheduler.conf|--kubeconfig=/etc/kubernetes/scheduler.config|' /etc/kubernetes/manifests/kube-scheduler.yaml
scheduler() { kubectl -n kube-system get pod -l component=kube-scheduler -o json | jq -e "$1" >/dev/null; }
until scheduler '.items[0].status.containerStatuses[0] | .ready == false and .restartCount > 0'; do sleep 0.5; done
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: horses
spec:
  replicas: 2
  selector:
    matchLabels:
      app: horses
  template:
    metadata:
      labels:
        app: horses
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: horses
        image: busybox:1.37
        command: [sleep, infinity]
YAML
