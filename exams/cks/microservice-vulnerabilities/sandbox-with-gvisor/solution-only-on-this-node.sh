# The RuntimeClass can also say on which nodes there is such a runtime
kubectl label node --selector '!node-role.kubernetes.io/control-plane' sandbox=gvisor
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
scheduling:
  nodeSelector:
    sandbox: gvisor
YAML
ssh worker sudo bash -s <<'NODE'
sed -i 's|^\[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc\]|[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runsc]\nruntime_type = "io.containerd.runsc.v1"\n&|' /etc/containerd/config.toml
systemctl restart containerd
NODE
kubectl -n menagerie get deployment monkeys -o yaml |
  yq '.spec.template.spec.runtimeClassName = "gvisor"' | kubectl replace -f -
kubectl -n menagerie rollout status deployment monkeys --timeout=60s
