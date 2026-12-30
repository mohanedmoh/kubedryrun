# After the Pods of flowers are ready, because this one stays Pending
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: freezer
spec:
  selector:
    matchLabels:
      app: freezer
  template:
    metadata:
      labels:
        app: freezer
    spec:
      terminationGracePeriodSeconds: 1
      nodeSelector:
        cooling: "yes"
      tolerations:
      - {key: cooling, operator: Equal, value: "yes"}
      containers:
      - name: freezer
        image: busybox:1.37
        command: [sleep, infinity]
YAML
