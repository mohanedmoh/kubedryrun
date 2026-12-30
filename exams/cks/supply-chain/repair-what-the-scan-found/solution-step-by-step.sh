file=/opt/course/scaffold/planks.yaml
yq -i '(select(.kind == "Deployment").spec.template.spec) |= (
  del(.hostPID) |
  .securityContext = {"runAsNonRoot": true, "runAsUser": 65534} |
  .volumes = [{"name": "page", "emptyDir": {"medium": "Memory"}}] |
  .containers[0].image = "busybox:1.37" |
  .containers[0].volumeMounts = [{"name": "page", "mountPath": "/var/www"}] |
  .containers[0].securityContext = {"readOnlyRootFilesystem": true, "capabilities": {"drop": ["NET_RAW"]}} |
  .containers[0].resources = {"requests": {"cpu": "5m", "memory": "8Mi"}, "limits": {"cpu": "1", "memory": "32Mi"}})' $file
kube-linter lint $file
kubectl create -f $file
kubectl -n scaffold rollout status deployment planks --timeout=60s
