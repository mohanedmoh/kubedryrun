# The last setting wins, both now and after a restart
forwards() {
  prints '^1$' ssh worker cat /proc/sys/net/ipv4/ip_forward
  prints '= *1$' ssh worker 'sudo /usr/lib/systemd/systemd-sysctl --cat-config | grep "^ *net.ipv4.ip_forward *=" | tail -n 1'
}
is_a_node() {
  kubectl wait node -l '!node-role.kubernetes.io/control-plane' --for=condition=Ready --timeout=2s
  prints '^(enabled|active)$' ssh worker sudo systemctl is-active kubelet
}

check 2 "The machine forwards packets, also after a restart" forwards
WITHIN=60 check 4 "The machine is a node, and it is ready" is_a_node
check 2 "The Pods of reapers run on it" ready deployment/reapers
