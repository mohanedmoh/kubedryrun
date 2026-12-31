url=http://169.254.169.254/latest/meta-data/
# As in setup.sh: a restart of the host forgets the way to this address
ip=$(kubectl -n outpost-cloud get pod -l app=metadata -o jsonpath='{.items[0].status.podIP}')
ip route replace 169.254.169.254/32 via "$ip" dev "$(ip route get "$ip" | grep -oP ' dev \K\S+')" onlink

only_the_agent() {
  prints machine-key kubectl exec deployment/agent -- wget -qO- -T2 $url
  must_fail kubectl exec deployment/shop -- wget -qO- -T2 $url
  must_fail kubectl exec deployment/stock -- wget -qO- -T2 $url
}
nothing_else_is_closed() {
  must_fail kubectl exec deployment/shop -- wget -qO- -T2 $url
  prints '12 lamps' kubectl exec deployment/shop -- wget -qO- -T2 http://stock
  prints '12 lamps' kubectl exec deployment/agent -- wget -qO- -T2 http://stock
  # Another namespace, and an address outside of the network of the Pods
  prints ok kubectl exec deployment/shop -- wget -qO- -T2 --no-check-certificate https://kubernetes.default.svc/healthz
}

check 4 "The agent reaches the metadata service, and the other Pods do not" only_the_agent
check 3 "The other Pods still reach everything else" nothing_else_is_closed
