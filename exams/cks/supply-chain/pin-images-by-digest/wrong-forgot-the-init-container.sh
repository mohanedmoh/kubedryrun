digest() { sudo crictl inspecti -o json "$1" | jq -r '.status.repoDigests[0]' | cut -d @ -f 2; }
kubectl -n notary set image deployment seal "web=nginx@$(digest nginx:1.29-alpine)" "stamp=busybox@$(digest busybox:1.37)"
kubectl -n notary rollout status deployment seal --timeout=60s
