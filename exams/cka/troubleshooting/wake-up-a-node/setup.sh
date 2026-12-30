ssh worker sudo bash -s <<'END'
sed -i 's|/etc/kubernetes/pki/ca.crt|/etc/kubernetes/pki/cluster-ca.crt|' /var/lib/kubelet/config.yaml
systemctl disable kubelet
systemctl restart kubelet
END
# Kubernetes notices after 50 seconds that a node is gone. Nobody has to wait for that here
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
kubectl patch "$node" --subresource=status --patch '
status:
  conditions:
  - type: Ready
    status: "Unknown"
    reason: NodeStatusUnknown
    message: Kubelet stopped posting node status.
'
until kubectl get "$node" -o jsonpath='{.spec.taints[*].key}' | grep -q unreachable; do sleep 0.5; done
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: lamp
spec:
  replicas: 2
  selector:
    matchLabels:
      app: lamp
  template:
    metadata:
      labels:
        app: lamp
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: lamp
        image: busybox:1.37
        command: [sleep, infinity]
YAML
