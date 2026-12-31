# The column is filled, but the operator still cannot do its work.
for name in aurora beatrice; do
  kubectl -n shipyard patch voyage $name --subresource=status --type=merge --patch '{"status": {"phase": "ReadyToSail"}}'
done
