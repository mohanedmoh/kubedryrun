kubectl label namespace mint pod-security.kubernetes.io/enforce=restricted pod-security.kubernetes.io/warn=restricted
kubectl -n mint get deployment press -o yaml | yq '
  .spec.template.spec[("initContainers", "containers")][].securityContext = {
    "runAsNonRoot": true, "runAsUser": 1000, "allowPrivilegeEscalation": false,
    "capabilities": {"drop": ["ALL"]}, "seccompProfile": {"type": "RuntimeDefault"}}' | kubectl replace -f -
kubectl -n mint rollout status deployment press --timeout=60s
