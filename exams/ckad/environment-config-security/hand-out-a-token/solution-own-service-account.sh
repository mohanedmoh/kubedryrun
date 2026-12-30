# A ServiceAccount can also say that its Pods get no token
kubectl -n hospital create token doctor --duration=480m > /opt/course/hospital/token.txt
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: ServiceAccount
metadata:
  name: radio
  namespace: hospital
automountServiceAccountToken: false
YAML
kubectl -n hospital set serviceaccount deployment radio radio
kubectl -n hospital rollout status deployment radio --timeout=60s
