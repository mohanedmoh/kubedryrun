route_is_accepted() {
  field httproute/schedule '{.status.parents[?(@.parentRef.name=="entrance")].conditions[?(@.type=="Accepted")].status}' True
  [[ $(kubectl -n stadium-entrance get gateway entrance -o jsonpath='{.spec.listeners[*].allowedRoutes.namespaces.selector.matchLabels.entrance}') == public ]] ||
    { echo "the Gateway has been changed"; return 1; }
}
page_opens() {
  prints 'Rovers against United' curl -s --max-time 2 http://stadium.localhost
}
grants() { kubectl -n stadium-office get referencegrants -o json; }
only_this_service() {
  grants | jq -e '[.items[].spec.to[]] | length > 0 and all(.[]; .kind == "Service" and .name == "schedule")' ||
    { echo "a ReferenceGrant in stadium-office must name the Service schedule, and nothing else"; return 1; }
  grants | jq -e '[.items[].spec.from[]] | length > 0 and all(.[]; .kind == "HTTPRoute" and .namespace == "stadium")' ||
    { echo "it must be for HTTPRoutes from the namespace stadium only"; return 1; }
}

check 2 "The Gateway accepts the route" route_is_accepted
check 2 "The page opens at stadium.localhost" page_opens
check 3 "In stadium-office, routes from stadium may only use the Service schedule" only_this_service
