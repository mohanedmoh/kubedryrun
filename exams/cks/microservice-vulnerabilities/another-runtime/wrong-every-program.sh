# Our own program was to keep the usual runtime.
kubectl apply -f - <<'YAML'
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: laboratory-sandbox
handler: test-handler
YAML
for deployment in samples scales; do
  kubectl -n laboratory patch deployment "$deployment" \
    --patch='{"spec": {"template": {"spec": {"runtimeClassName": "laboratory-sandbox"}}}}'
  kubectl -n laboratory rollout status deployment "$deployment" --timeout=60s
done
