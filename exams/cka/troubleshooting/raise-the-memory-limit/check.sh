memory() { kubectl get deployment crusher -o jsonpath="{.spec.template.spec.containers[?(@.name=='$1')].resources.$2.memory}"; }
has_enough() {
  prints '^64Mi$' memory stones requests
  prints '^128Mi$' memory stones limits
  prints '^16Mi$' memory belt requests
  prints '^32Mi$' memory belt limits
  ready deployment/crusher
  prints 'the stones are in' kubectl logs deployment/crusher -c stones
}

check 2 "The name of the container" prints '^stones$' cat /opt/course/quarry/container.txt
check 3 "This container has enough memory, and the other one is unchanged" has_enough
