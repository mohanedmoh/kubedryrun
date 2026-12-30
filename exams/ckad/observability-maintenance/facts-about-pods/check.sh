ip_address() {
  local ip
  ip=$(kubectl get pod music -o jsonpath='{.status.podIP}')
  [[ $(cat /opt/course/school/ip.txt) == "$ip" ]] || { echo "the IP address is $ip, the file says: $(cat /opt/course/school/ip.txt)"; return 1; }
}
# "kubectl get -o name" writes pod/ before each name. That is fine too
names() {
  local names
  names=$(sed 's#^pod/##' /opt/course/school/names.txt | xargs)
  prints "^$names$" kubectl get pod --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[*].metadata.name}'
}

check 2 "The IP address of the Pod music" ip_address
check 2 "The names of all Pods, the oldest first" names
check 1 "The list of books was copied" prints '^all books about history$' cat /opt/course/school/list.txt
