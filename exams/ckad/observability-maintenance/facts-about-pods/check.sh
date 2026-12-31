right_uid() {
  local uid
  uid=$(kubectl get pod music -o jsonpath='{.metadata.uid}')
  [[ $(cat /opt/course/school/uid.txt) == "$uid" ]] || { echo "the UID is $uid, the file says: $(head -n 3 /opt/course/school/uid.txt)"; return 1; }
}
# "kubectl get -o name" writes pod/ before each name. That is fine too
names() {
  local names
  names=$(sed 's#^pod/##' /opt/course/school/names.txt | xargs)
  prints "^$names$" kubectl get pod --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[*].metadata.name}'
}

check 2 "The UID of the Pod music" right_uid
check 2 "The names of all Pods, the oldest first" names
check 1 "The list of books was copied" prints '^all books about history$' cat /opt/course/school/list.txt
