web_reaches_the_api() {
  prints 'this is api' kubectl exec web -- wget -qO- -T 2 http://api
  must_fail kubectl exec db -- wget -qO- -T 1 http://api
  must_fail kubectl exec visitor -- wget -qO- -T 1 http://api
}
api_reaches_the_database() {
  prints 'this is db' kubectl exec api -- wget -qO- -T 2 http://db:6379
  must_fail kubectl exec web -- wget -qO- -T 1 http://db:6379
  must_fail kubectl exec visitor -- wget -qO- -T 1 http://db:6379
}
# The Pod visitor stands for all Pods that no policy names
others_are_closed() {
  local visitor
  visitor=$(kubectl get pod visitor -o jsonpath='{.status.podIP}')
  web_reaches_the_api
  must_fail kubectl exec api -- wget -qO- -T 1 http://web
  must_fail kubectl exec web -- wget -qO- -T 1 "http://$visitor"
}

check 3 "Only web reaches the API" web_reaches_the_api
check 3 "Only the API reaches the database" api_reaches_the_database
check 2 "Nothing else accepts connections" others_are_closed
