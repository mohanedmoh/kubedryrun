kubectl explain feeding.spec.schedule --recursive > /opt/course/zoo/schedule.txt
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
    days: [Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday]
YAML
