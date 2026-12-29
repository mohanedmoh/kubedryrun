service_answers() {
  local ip
  ip=$(kubectl get service tickets -o jsonpath='{.spec.clusterIP}')
  prints 'Two tickets' curl -s --max-time 2 "http://$ip:8080"
}
ingress_answers() {
  field ingress/tickets '{.spec.ingressClassName}' nginx
  prints 'Two tickets' curl -s --max-time 2 http://museum.localhost
  prints 'Two tickets' curl -s --max-time 2 http://museum.localhost/index.html
}

check 2 "The Service answers on port 8080" service_answers
check 3 "The page opens through the Ingress" ingress_answers
