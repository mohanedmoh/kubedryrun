# Now all new Pods of this node get gVisor, also the keeper.
ssh worker sudo bash -s <<'NODE'
sed -i 's/default_runtime_name = "runc"/default_runtime_name = "runsc"/' /etc/containerd/config.toml
cat >> /etc/containerd/config.toml <<'TOML'

[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runsc]
  runtime_type = "io.containerd.runsc.v1"
TOML
systemctl restart containerd
NODE
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
YAML
kubectl -n menagerie patch deployment monkeys -p '{"spec": {"template": {"spec": {"runtimeClassName": "gvisor"}}}}'
kubectl -n menagerie rollout restart deployment keeper
kubectl -n menagerie rollout status deployment monkeys --timeout=60s
