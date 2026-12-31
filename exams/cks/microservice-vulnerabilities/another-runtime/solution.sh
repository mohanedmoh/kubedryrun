# The name of a runtime stands behind "runtimes." In a cluster with gVisor or Kata Containers, it is often "runsc" or "kata"
sudo grep 'runtimes\.' /etc/containerd/config.toml

kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: laboratory-sandbox
handler: test-handler
YAML
kubectl -n laboratory patch deployment samples \
  --patch='{"spec": {"template": {"spec": {"runtimeClassName": "laboratory-sandbox"}}}}'
kubectl -n laboratory rollout status deployment samples --timeout=60s
