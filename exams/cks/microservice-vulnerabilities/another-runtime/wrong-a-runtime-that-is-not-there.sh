# "runsc" is gVisor. containerd does not know it here, so the new Pod never starts.
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: laboratory-sandbox
handler: runsc
YAML
kubectl -n laboratory patch deployment samples \
  --patch='{"spec": {"template": {"spec": {"runtimeClassName": "laboratory-sandbox"}}}}'
