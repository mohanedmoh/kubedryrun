# The ID of an image is the digest of its settings. A registry knows the image by another digest.
id() { sudo crictl inspecti -o json "$1" | jq -r .status.id; }
kubectl -n notary set image deployment seal "web=nginx@$(id nginx:1.29-alpine)" \
  "warm-up=busybox@$(id busybox:1.37)" "stamp=busybox@$(id busybox:1.37)"
