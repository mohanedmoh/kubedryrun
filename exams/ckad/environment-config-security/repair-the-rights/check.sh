may() { kubectl auth can-i --as=system:serviceaccount:dairy:cheese "$@"; }
only_lists_deployments() {
  may list deployments.apps
  must_fail may delete deployments.apps
  must_fail may list pods
  must_fail may list deployments.apps -n default
}
application_works() {
  field deployment/cheese '{.spec.template.spec.serviceAccountName}' cheese
  prints 'I can see the Deployments' kubectl logs deployment/cheese --tail=1
}

check 1 "The error message was saved" grep -F 'cannot list resource "deployments" in API group "apps"' /opt/course/dairy/error.txt
check 3 "The application may list Deployments here, and nothing else" only_lists_deployments
check 2 "The application works" application_works
