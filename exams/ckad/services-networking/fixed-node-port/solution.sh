kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Service
metadata:
  name: timetable
  namespace: ferry
spec:
  type: NodePort
  selector:
    app: timetable
  ports:
  - port: 8080
    targetPort: 80
    nodePort: 30090
YAML
