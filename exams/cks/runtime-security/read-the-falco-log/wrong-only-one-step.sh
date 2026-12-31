# slots started a new program, but nobody had opened a shell there before.
printf 'pod=slots-84c7b9f6d-h5j2w\ncommand=./slots --update\n' > /opt/course/casino/answer.txt
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
  namespace: casino
spec:
  podSelector:
    matchLabels:
      game: slots
  policyTypes: [Ingress, Egress]
YAML
