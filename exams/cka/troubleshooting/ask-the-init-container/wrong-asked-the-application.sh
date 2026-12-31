# The application has no log, because it never ran.
kubectl -n stables logs deployment/coach -c coach > /opt/course/stables/error.txt 2>&1 || true
kubectl -n stables patch configmap plan --patch '{"data": {"horses": "4"}}'
kubectl -n stables rollout restart deployment coach
kubectl -n stables rollout status deployment coach --timeout=60s
