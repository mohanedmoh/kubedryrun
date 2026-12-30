# The Deployment "stock" is in this namespace too, and it still reaches the address.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: no-metadata
  namespace: outpost
spec:
  podSelector:
    matchLabels:
      app: shop
  policyTypes: [Egress]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except: [169.254.169.254/32]
YAML
