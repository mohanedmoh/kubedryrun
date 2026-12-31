# An empty podSelector means all Pods of the namespace.
printf 'pod=blackjack-6b8d9c7f5-t9r3x\ncommand=/tmp/dealer --to 203.0.113.99:4444\n' > /opt/course/casino/answer.txt
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
  namespace: casino
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
YAML
