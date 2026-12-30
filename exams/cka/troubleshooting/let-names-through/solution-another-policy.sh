# Policies for the same Pod add up, so a second one works as well. This one allows port 53 to every address.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: feeder-dns
  namespace: aviary
spec:
  podSelector:
    matchLabels:
      app: feeder
  policyTypes: [Egress]
  egress:
  - ports:
    - {port: 53, protocol: UDP}
    - {port: 53, protocol: TCP}
YAML
