# Only the two steps of the question. The Pod that is in both lists is the right one
jq -r 'select(.output_fields."k8s.ns.name" == "casino" and
    (.rule == "Terminal shell in container" or .rule == "Drop and execute new binary in container")) |
  "\(.time) \(.rule): \(.output_fields."k8s.pod.name"): \(.output_fields."proc.cmdline")"' /opt/course/casino/falco.json

cat > /opt/course/casino/answer.txt <<'TEXT'
pod=blackjack-6b8d9c7f5-t9r3x
command=/tmp/dealer --to 203.0.113.99:4444
TEXT

# The Pods of the Deployment have the label game=blackjack. A policy without rules allows nothing
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
  namespace: casino
spec:
  podSelector:
    matchLabels:
      game: blackjack
  policyTypes: [Ingress, Egress]
YAML
