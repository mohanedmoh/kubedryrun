# "Init:Error" and "Init:CrashLoopBackOff" mean that a container fails that runs before the application
kubectl -n stables get pods
kubectl -n stables describe pods
kubectl -n stables logs deployment/coach -c horses > /opt/course/stables/error.txt

kubectl -n stables patch configmap plan --patch '{"data": {"horses": "4"}}'
# A new Pod sees the change at once. The old one would wait for its next try
kubectl -n stables rollout restart deployment coach
kubectl -n stables rollout status deployment coach --timeout=60s
