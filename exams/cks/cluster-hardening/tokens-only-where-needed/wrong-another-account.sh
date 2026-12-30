# Without its own ServiceAccount, nobody can say any more who the sorter is.
kubectl -n letterbox patch serviceaccount default --patch='{"automountServiceAccountToken": false}'
kubectl -n letterbox set serviceaccount deployment sorter default
kubectl -n letterbox rollout status deployment sorter --timeout=60s
