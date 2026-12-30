kubectl -n hospital create token doctor --duration=8h > /opt/course/hospital/token.txt
# In the exam, kubectl edit does the same
kubectl -n hospital patch deployment radio --patch '{"spec": {"template": {"spec": {"automountServiceAccountToken": false}}}}'
kubectl -n hospital rollout status deployment radio --timeout=60s
