# The Service is fine now, but nobody can look at the Pod any more.
for pod in $(kubectl -n kennel get pod -l app=dogs -o jsonpath='{.items[*].metadata.name}'); do
  if kubectl -n kennel exec "$pod" -- grep meow /www/index.html; then
    echo "$pod" > /opt/course/kennel/pod.txt
    kubectl -n kennel delete pod "$pod"
  fi
done
kubectl -n kennel rollout status deployment dogs --timeout=60s
