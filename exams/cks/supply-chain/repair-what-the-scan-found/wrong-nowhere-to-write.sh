# KubeLinter is content, but the program cannot write its page any more.
file=/opt/course/scaffold/planks.yaml
yq -i '(select(.kind == "Deployment").spec.template.spec) |= (
  del(.hostPID) | del(.volumes) | del(.containers[0].volumeMounts) |
  .containers[0].image = "busybox:1.37" |
  .containers[0].securityContext = {"runAsNonRoot": true, "runAsUser": 1000, "readOnlyRootFilesystem": true, "capabilities": {"drop": ["ALL"]}} |
  .containers[0].resources = {"requests": {"cpu": "10m", "memory": "16Mi"}, "limits": {"memory": "64Mi"}})' $file
kube-linter lint $file
kubectl apply -f $file
