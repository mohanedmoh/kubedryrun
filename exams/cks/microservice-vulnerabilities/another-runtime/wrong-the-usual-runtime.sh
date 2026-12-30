# "runc" is what every Pod gets anyway.
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: laboratory-sandbox
handler: runc
YAML
kubectl -n laboratory patch deployment samples \
  --patch='{"spec": {"template": {"spec": {"runtimeClassName": "laboratory-sandbox"}}}}'
kubectl -n laboratory rollout status deployment samples --timeout=60s
