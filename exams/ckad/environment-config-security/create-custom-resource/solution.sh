kubectl api-resources --api-group=zoo.example.com
kubectl explain feeding.spec
kubectl explain feeding.spec.schedule > /opt/course/zoo/schedule.txt
kubectl apply -f - <<'YAML'
apiVersion: zoo.example.com/v1
kind: Feeding
metadata:
  name: lions
  namespace: zoo
spec:
  animal: lion
  food: meat
  schedule:
    hour: 14
YAML
