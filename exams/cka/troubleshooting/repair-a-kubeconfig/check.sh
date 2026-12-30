file=/opt/course/mailroom/courier.kubeconfig

courier() { kubectl --kubeconfig=$file "$@"; }
is_the_courier() { prints '^system:serviceaccount:mailroom:courier$' courier auth whoami -o jsonpath='{.status.userInfo.username}'; }
command_works() {
  prints '^configmap/parcels$' courier get configmaps -o name
  is_the_courier
}
is_secure() {
  is_the_courier
  courier config view --raw --minify -o json | jq -e '.clusters[0].cluster |
    (has("insecure-skip-tls-verify") | not) and (.server | startswith("https://"))' ||
    { echo "kubectl does not check the certificate of the API server"; return 1; }
}

check 4 "The command works for the user courier" command_works
check 2 "The connection is secure" is_secure
