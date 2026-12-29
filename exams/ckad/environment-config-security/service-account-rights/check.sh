may() { kubectl auth can-i --as=system:serviceaccount:airport:board "$@"; }
only_reads_pods() {
  kubectl get serviceaccount board
  may get pods
  may list pods
  must_fail may delete pods
  must_fail may watch pods
  must_fail may get secrets
  must_fail may list pods -n default
}
# Asks the API with the token that the Pod really has
application_reads_pods() {
  ready deployment/board
  # shellcheck disable=SC2016 # the shell in the Pod expands it
  prints '"kind": ?"PodList"' kubectl exec deployment/board -- sh -c '
    folder=/var/run/secrets/kubernetes.io/serviceaccount
    wget -qO- -T 3 --no-check-certificate --header "Authorization: Bearer $(cat $folder/token)" \
      https://kubernetes.default.svc/api/v1/namespaces/airport/pods?limit=1'
}

check 4 "The ServiceAccount may get and list Pods here, and nothing else" only_reads_pods
check 3 "The application can list the Pods" application_reads_pods
