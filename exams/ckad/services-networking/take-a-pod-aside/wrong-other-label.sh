# Neither the Service nor the Deployment looks at the label "size".
for pod in $(kubectl -n kennel get pod -l app=dogs -o jsonpath='{.items[*].metadata.name}'); do
  if kubectl -n kennel exec "$pod" -- grep meow /www/index.html; then
    echo "$pod" > /opt/course/kennel/pod.txt
    kubectl -n kennel label pod "$pod" size=small --overwrite
  fi
done
