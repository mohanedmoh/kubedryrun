# A policy can only allow. So it allows every address except this one, and names the Pods that it is about.
kubectl apply -f - <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: no-metadata
  namespace: outpost
spec:
  podSelector:
    matchExpressions:
    - {key: app, operator: NotIn, values: [agent]}
  policyTypes: [Egress]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except: [169.254.169.254/32]
YAML
