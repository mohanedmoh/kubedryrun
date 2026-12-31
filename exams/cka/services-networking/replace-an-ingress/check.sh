gateway_listens() {
  field gateway/planetarium '{.spec.gatewayClassName}' traefik
  field gateway/planetarium '{.spec.listeners[?(@.port==80)].protocol}' HTTP
  field gateway/planetarium '{.status.conditions[?(@.type=="Programmed")].status}' True
}
route_belongs_to_it() {
  field httproute/planetarium '{.spec.hostnames[*]}' planetarium.localhost
  field httproute/planetarium '{.spec.parentRefs[*].name}' planetarium
  field httproute/planetarium '{.status.parents[0].conditions[?(@.type=="Accepted")].status}' True
}
# As long as the Ingress is there, nobody knows which of the two answers
pages_open_without_the_ingress() {
  must_fail kubectl get ingress planetarium
  # Traefik may answer with a deleted Ingress for two more seconds. These five requests take four
  curl -s -o /dev/null --max-time 2 --rate 1/s 'http://planetarium.localhost?[1-5]'
  prints 'rings of Saturn' curl -s --max-time 2 http://planetarium.localhost
  prints 'Seats in row 7' curl -s --max-time 2 http://planetarium.localhost/tickets
}

check 2 "The Gateway listens on port 80" gateway_listens
check 2 "The HTTPRoute belongs to it and has the right host" route_belongs_to_it
check 3 "Both pages open without the Ingress" pages_open_without_the_ingress
