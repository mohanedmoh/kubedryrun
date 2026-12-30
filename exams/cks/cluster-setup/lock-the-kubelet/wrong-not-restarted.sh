# The kubelet reads its configuration only when it starts.
ssh worker <<'NODE'
sudo yq -i '
  .authentication.anonymous.enabled = false |
  .authorization.mode = "Webhook" |
  .readOnlyPort = 0' /var/lib/kubelet/config.yaml
NODE
