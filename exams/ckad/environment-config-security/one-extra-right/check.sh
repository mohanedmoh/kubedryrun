tunnel_is_open() {
  ready deployment/digger
  prints 'the tunnel is open' kubectl logs deployment/digger
  prints 'ip address add 192.0.2.7/32 dev lo' kubectl get deployment digger -o jsonpath='{.spec.template.spec.containers[0].command}'
}
# Every capability is one bit, and NET_ADMIN is number 12
only_net_admin() {
  tunnel_is_open
  prints 'CapBnd:\s0000000000001000$' kubectl exec deployment/digger -- grep CapBnd /proc/1/status
}

check 2 "The container can add its address" tunnel_is_open
check 3 "It has the capability NET_ADMIN, and no other" only_net_admin
