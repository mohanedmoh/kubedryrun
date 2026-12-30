may() { kubectl auth can-i --as=system:serviceaccount:shipyard:harbour-master "$@"; }
# A phase that somebody wrote by hand looks the same, so ask for the right as well
operator_writes() {
  may patch voyages.shipyard.example.com --subresource=status
  prints '^ReadyToSail ReadyToSail$' kubectl get voyages -o jsonpath='{.items[*].status.phase}'
  prints 'the phase is written' kubectl logs deployment/harbour-master --tail=1
}
nothing_else() {
  may patch voyages.shipyard.example.com --subresource=status
  must_fail may patch voyages.shipyard.example.com
  must_fail may delete voyages.shipyard.example.com
  must_fail may get secrets
  must_fail may patch voyages.shipyard.example.com --subresource=status -n default
}

check 4 "The operator writes the phase of both Voyages" operator_writes
check 3 "It got no other right" nothing_else
