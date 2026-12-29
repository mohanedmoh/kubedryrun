status() { kubectl exec keeper -- grep -E 'CapBnd|NoNewPrivs' /proc/1/status; }
no_extra_rights() {
  prints 'NoNewPrivs:\s1' status
  prints 'CapBnd:\s0000000000000000' status
}
only_tmp_is_writable() {
  prints ' / \S+ ro,' kubectl exec keeper -- grep ' / ' /proc/mounts
  kubectl exec keeper -- sh -c 'echo x > /tmp/kubedryrun && rm /tmp/kubedryrun'
}

check 1 "The Pod runs as the user 1000" prints '^1000$' kubectl exec keeper -- id -u
check 2 "It has no capabilities and cannot get more rights" no_extra_rights
check 2 "Only /tmp can be written to" only_tmp_is_writable
