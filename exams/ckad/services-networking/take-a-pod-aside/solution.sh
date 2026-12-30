for pod in $(kubectl -n kennel get pod -l app=dogs -o jsonpath='{.items[*].metadata.name}'); do
  echo "$pod says $(kubectl -n kennel exec "$pod" -- wget -qO- http://127.0.0.1)"
done | tee answers.txt
pod=$(awk '/meow/ { print $1 }' answers.txt)
echo "$pod" > /opt/course/kennel/pod.txt

# The Service and the Deployment find their Pods by the label "app"
kubectl -n kennel label pod "$pod" app=quarantine --overwrite
kubectl -n kennel rollout status deployment dogs --timeout=60s
