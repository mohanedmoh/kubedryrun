# The Pods that already run keep their token. Only new Pods get none.
for account in sorter courier default; do
  kubectl -n mailroom patch serviceaccount $account --patch='{"automountServiceAccountToken": false}'
done
