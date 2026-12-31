everyone_has_a_name() {
  local number
  kubectl get service singers -o name
  for number in 0 1 2; do
    prints "^singers-$number$" kubectl exec singers-0 -- wget -qO- -T2 "http://singers-$number.singers:8080"
  done
}
leads_to_all_pods() {
  local pods found
  kubectl get service singers -o name
  pods=$(kubectl get pod -l app=singers -o jsonpath='{range .items[*]}{.status.podIP}{"\n"}{end}' | sort)
  found=$(kubectl exec singers-0 -- nslookup -type=a singers.choir.svc.cluster.local | awk '/^Name:/ { name = 1 } name && /^Address:/ { print $2 }' | sort)
  [[ $found == "$pods" ]] || { echo "singers leads to: ${found:-nothing}"; return 1; }
}

check 3 "The Pods reach each other by name" everyone_has_a_name
check 2 "The name singers leads to all Pods" leads_to_all_pods
check 2 "The full name of singers-2" prints '^singers-2\.singers\.choir\.svc\.cluster\.local\.?$' cat /opt/course/choir/name.txt
