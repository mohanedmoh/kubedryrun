proxy_works() {
  local found
  found=$(kubectl -n kube-system get daemonset kube-proxy -o jsonpath='{.status.numberReady} of {.status.desiredNumberScheduled}')
  [[ $found == "2 of 2" ]] || { echo "kube-proxy is ready on $found nodes"; return 1; }
}
pumps_answer() {
  prints 'pumps are running' kubectl exec engineer -- wget -qO- -T2 http://pumps
  prints 'tanks are full' kubectl exec engineer -- wget -qO- -T2 http://tanks
}

check 1 "The name of the component" prints '^(kube-)?proxy' cat /opt/course/refinery/component.txt
WITHIN=60 check 4 "It works on both nodes" proxy_works
WITHIN=30 check 2 "Both Services answer" pumps_answer
