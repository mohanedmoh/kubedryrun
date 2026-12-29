file_is_accepted() {
  local found
  found=$(kubectl apply --dry-run=server -o name -f /opt/course/marina/app.yaml | sort | tr '\n' ' ')
  [[ $found == "deployment.apps/ferries ingress.networking.k8s.io/ferries service/ferries " ]] ||
    { echo "the file should have a Deployment, a Service and an Ingress, found: $found"; return 1; }
}
application_answers() {
  ready deployment/ferries
  field deployment/ferries '{.status.readyReplicas}' 2
  prints 'Welcome to nginx' curl -s --max-time 2 http://marina.localhost
  # nginx itself has no such page. If the Ingress did not know the path, the answer would not come from nginx.
  prints 'nginx/1\.' curl -s --max-time 2 http://marina.localhost/timetable
}

check 3 "The cluster accepts the file" file_is_accepted
check 3 "The application answers through its Ingress" application_answers
