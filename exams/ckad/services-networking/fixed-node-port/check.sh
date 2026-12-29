opens() { prints 'Welcome to nginx' curl -s --max-time 2 "http://$1"; }
inside() {
  opens "$(kubectl get service timetable -o jsonpath='{.spec.clusterIP}'):8080"
}
outside() {
  opens "$(kubectl get node -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}'):30090"
}

check 2 "The Service answers on port 8080 in the cluster" inside
check 3 "The node answers on port 30090" outside
