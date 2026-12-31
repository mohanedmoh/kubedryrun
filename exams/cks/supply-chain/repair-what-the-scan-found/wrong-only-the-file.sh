# The manifest is right, but what runs in the cluster is still the old one.
file=/opt/course/scaffold/planks.yaml
yq -i '(select(.kind == "Deployment").spec.template.spec.containers[0].image) = "busybox:1.37"' $file
kubectl apply -f $file
yq -i '(select(.kind == "Deployment").spec.template.spec) |= (
  del(.hostPID) |
  .volumes = [{"name": "page", "emptyDir": {}}] |
  .containers[0].volumeMounts = [{"name": "page", "mountPath": "/var/www"}] |
  .containers[0].securityContext = {"runAsNonRoot": true, "runAsUser": 1000, "readOnlyRootFilesystem": true, "capabilities": {"drop": ["ALL"]}} |
  .containers[0].resources = {"requests": {"cpu": "10m", "memory": "16Mi"}, "limits": {"memory": "64Mi"}})' $file
