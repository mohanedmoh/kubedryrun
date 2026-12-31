kubectl create configmap rates --from-literal=TARIFF=night-2.40
# The folder stays when the machine starts again, and the variable does not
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
        command: [sh, -c, "[ -s /meter/index.html ] || echo $TARIFF > /meter/index.html; exec httpd -f -p 8080 -h /meter"]
        env:
        - name: TARIFF
          valueFrom:
            configMapKeyRef:
              name: rates
              key: TARIFF
        readinessProbe:
          tcpSocket:
            port: 8080
          periodSeconds: 1
        volumeMounts:
        - name: meter
          mountPath: /meter
      volumes:
      - name: meter
        emptyDir: {}
YAML
kubectl rollout status deployment meter --timeout=90s
kubectl patch configmap rates --patch '{"data": {"TARIFF": "winter-2.75"}}'
