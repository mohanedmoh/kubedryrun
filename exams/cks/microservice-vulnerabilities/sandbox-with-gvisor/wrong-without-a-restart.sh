# containerd does not read its new settings by itself, so the new Pod does not start.
ssh worker sudo tee -a /etc/containerd/config.toml <<'TOML'

[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runsc]
  runtime_type = "io.containerd.runsc.v1"
TOML
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
YAML
kubectl -n menagerie patch deployment monkeys -p '{"spec": {"template": {"spec": {"runtimeClassName": "gvisor"}}}}'
