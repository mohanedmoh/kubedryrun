# The memory of a running Pod can be changed too, but the next Pod of the Deployment has the old limit again.
echo stones > /opt/course/quarry/container.txt
pod=$(kubectl -n quarry get pod -l app=crusher -o jsonpath='{.items[0].metadata.name}')
kubectl -n quarry patch pod "$pod" --subresource=resize --patch '
spec:
  containers:
  - name: stones
    resources:
      requests: {memory: 64Mi}
      limits: {memory: 128Mi}
'
