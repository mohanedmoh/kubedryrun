kubectl create configmap rates --from-literal=TARIFF=night-2.40
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: meter
spec:
  revisionHistoryLimit: 0
  selector:
    matchLabels:
      app: meter
  template:
    metadata:
      labels:
        app: meter
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: meter
        image: busybox:1.37
        command: [sleep, infinity]
        env:
        - name: TARIFF
          valueFrom:
            configMapKeyRef:
              name: rates
              key: TARIFF
YAML
kubectl rollout status deployment meter --timeout=90s
kubectl patch configmap rates --patch '{"data": {"TARIFF": "winter-2.75"}}'
