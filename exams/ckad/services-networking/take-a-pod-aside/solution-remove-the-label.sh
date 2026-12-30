# The IP address leads to the name as well
for ip in $(kubectl -n kennel get endpointslices -l kubernetes.io/service-name=dogs -o jsonpath='{.items[*].endpoints[*].addresses[0]}'); do
  if curl -s --max-time 2 "http://$ip" | grep meow; then
    pod=$(kubectl -n kennel get pod --field-selector "status.podIP=$ip" -o jsonpath='{.items[0].metadata.name}')
  fi
done
echo "$pod" > /opt/course/kennel/pod.txt
kubectl -n kennel label pod "$pod" app-
kubectl -n kennel rollout status deployment dogs --timeout=60s
