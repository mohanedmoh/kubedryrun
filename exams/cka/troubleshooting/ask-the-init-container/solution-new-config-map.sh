pod=$(kubectl -n stables get pod -l app=coach -o name)
kubectl -n stables logs "$pod" -c horses > /opt/course/stables/error.txt
kubectl -n stables create configmap plan --from-literal=passengers=6 --from-literal=horses=4 --dry-run=client -o yaml | kubectl replace -f -
kubectl -n stables delete "$pod"
kubectl -n stables rollout status deployment coach --timeout=60s
