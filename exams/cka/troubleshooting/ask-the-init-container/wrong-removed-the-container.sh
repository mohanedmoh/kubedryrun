# The application starts, but without its horses.
kubectl -n stables logs deployment/coach -c horses > /opt/course/stables/error.txt
kubectl -n stables patch deployment coach --type=json --patch '[{"op": "remove", "path": "/spec/template/spec/initContainers/1"}]'
kubectl -n stables rollout status deployment coach --timeout=60s
