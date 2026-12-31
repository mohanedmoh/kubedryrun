password=$(kubectl get secret db -o jsonpath='{.data.password}' | base64 --decode)
environment() { kubectl exec deployment/orders -c "$1" -- cat /proc/1/environ | tr '\0' '\n'; }
not_in_the_environment() {
  local container
  ready deployment/orders
  for container in web sync; do
    ! environment $container | grep -F "$password" || { echo "The container $container still has the password in its environment"; return 1; }
  done
  prints '^SHOP=Station Road$' environment web
}
only_the_owner_reads_it() {
  ready deployment/orders
  [[ $(kubectl exec deployment/orders -c web -- cat /etc/db/password) == "$password" ]] ||
    { echo "The file /etc/db/password does not have the password in it"; return 1; }
  prints '^400$' kubectl exec deployment/orders -c web -- stat -L -c %a /etc/db/password
}
sync_has_nothing() {
  only_the_owner_reads_it
  must_fail kubectl exec deployment/orders -c sync -- ls /etc/db/password
}

check 3 "No container has the password in its environment" not_in_the_environment
check 2 "The container web finds it in a file that only the owner can read" only_the_owner_reads_it
check 1 "The container sync does not get the file" sync_has_nothing
