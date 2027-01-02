service_works() {
  field service/booth '{.spec.type}' LoadBalancer
  field service/booth '{.spec.ports[0].port}' 8080
  ready deployment/booth
  prints 'Welcome to nginx' kubectl exec deployment/booth -- wget -T 3 -qO- http://booth:8080
}
address_noted() {
  prints '^<pending>$' cat /opt/course/boxoffice/external-ip.txt # lint: not in the question
}

WITHIN=30 check 4 "The Service booth is a LoadBalancer that reaches the Pods" service_works
check 2 "The state of the external address was noted" address_noted
