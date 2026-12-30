ssh worker <<'NODE'
sudo grep -A3 runtimes /etc/containerd/config.toml
sudo tee -a /etc/containerd/config.toml <<'TOML'

[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runsc]
  runtime_type = "io.containerd.runsc.v1"
TOML
# containerd reads its settings only at the start. The containers go on running meanwhile
sudo systemctl restart containerd
NODE

kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
YAML
kubectl -n menagerie patch deployment monkeys -p '{"spec": {"template": {"spec": {"runtimeClassName": "gvisor"}}}}'

kubectl -n menagerie rollout status deployment monkeys --timeout=60s
kubectl -n menagerie exec deployment/monkeys -- dmesg
