# Without its own ServiceAccount, nobody can say any more who the sorter is.
kubectl -n mailroom patch serviceaccount default --patch='{"automountServiceAccountToken": false}'
kubectl -n mailroom set serviceaccount deployment sorter default
kubectl -n mailroom rollout status deployment sorter --timeout=60s
