# opens <namespace> <pod> <page>: this Pod gets an answer
opens() { kubectl -n "$1" exec "$2" -- wget -qO- -T2 "http://$3"; }

master_gets_in_alone() {
  prints 'Welcome to the recipes' opens distillery-cellar master recipes.distillery
  must_fail kubectl -n distillery-cellar exec apprentice -- wget -qO- -T2 http://recipes.distillery
}
namespace_counts() {
  prints 'Welcome to the recipes' opens distillery-cellar master recipes.distillery
  must_fail kubectl exec visitor -- wget -qO- -T2 http://recipes
  prints 'Welcome to the shop' opens distillery visitor shop
}
only_port_80() {
  local address
  address=$(kubectl get pod recipes -o jsonpath='{.status.podIP}')
  prints 'Welcome to the recipes' opens distillery-cellar master "$address"
  must_fail kubectl -n distillery-cellar exec master -- wget -qO- -T2 "http://$address:8080" # lint: not in the question
}

check 3 "The master gets in, the apprentice does not" master_gets_in_alone
check 2 "The visitor does not get in, and the shop is open" namespace_counts
check 1 "The master gets in on port 80 only" only_port_80
