# This describes the whole spec, and shows no fields below "schedule".
kubectl explain feeding.spec > /opt/course/zoo/schedule.txt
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
