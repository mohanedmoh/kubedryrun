# The first one is for all Pods. Policies add up, so the second one gives the agent back what it needs.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: no-metadata
  namespace: outpost
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except: [169.254.169.254/32]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: agent-metadata
  namespace: outpost
spec:
  podSelector:
    matchLabels:
      app: agent
  policyTypes: [Egress]
  egress:
  - to:
    - ipBlock:
        cidr: 169.254.169.254/32
YAML
