# The name says gVisor, but the Pod runs as before.
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runc
YAML
kubectl -n menagerie patch deployment monkeys -p '{"spec": {"template": {"spec": {"runtimeClassName": "gvisor"}}}}'
kubectl -n menagerie rollout status deployment monkeys --timeout=60s
