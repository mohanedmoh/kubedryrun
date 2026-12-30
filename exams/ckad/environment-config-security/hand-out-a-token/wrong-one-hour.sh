# Without --duration, a token is valid for one hour.
kubectl -n hospital create token doctor > /opt/course/hospital/token.txt
kubectl -n hospital patch deployment radio --patch '{"spec": {"template": {"spec": {"automountServiceAccountToken": false}}}}'
kubectl -n hospital rollout status deployment radio --timeout=60s
