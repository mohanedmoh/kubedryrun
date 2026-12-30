kubectl apply -f - <<'YAML'
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: newsroom-urgent
value: 1000
YAML
kubectl -n newsroom get deployment press -o yaml | yq '
  del(.spec.template.spec.nodeSelector) |
  .spec.template.spec.priorityClassName = "newsroom-urgent" |
  .spec.template.spec.affinity.nodeAffinity.preferredDuringSchedulingIgnoredDuringExecution =
    [{"weight": 100, "preference": {"matchExpressions": [{"key": "disk", "operator": "In", "values": ["ssd"]}]}}]
' > press.yaml
kubectl replace --force -f press.yaml
kubectl -n newsroom rollout status deployment press --timeout=60s
