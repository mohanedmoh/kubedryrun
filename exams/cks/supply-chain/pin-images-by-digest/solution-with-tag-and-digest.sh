# The tag may stay as a help for the reader. Only the digest counts
digest() { sudo crictl inspecti -o json "$1" | jq -r '.status.repoDigests[0]' | cut -d @ -f 2; }
kubectl -n notary set image deployment seal "web=nginx:1.29-alpine@$(digest nginx:1.29-alpine)" \
  "warm-up=busybox:1.37@$(digest busybox:1.37)" "stamp=busybox:1.37@$(digest busybox:1.37)"
kubectl -n notary rollout status deployment seal --timeout=60s
