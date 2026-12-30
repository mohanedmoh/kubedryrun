node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
kubectl delete "$node"
ssh worker sudo bash -s <<'END'
kubeadm reset --force
systemctl disable --now kubelet
sysctl -w net.ipv4.ip_forward=0
END
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: reapers
spec:
  replicas: 2
  selector:
    matchLabels:
      app: reapers
  template:
    metadata:
      labels:
        app: reapers
    spec:
      terminationGracePeriodSeconds: 1
      nodeSelector:
        disk: ssd
      containers:
      - name: reapers
        image: busybox:1.37
        command: [sleep, infinity]
YAML
