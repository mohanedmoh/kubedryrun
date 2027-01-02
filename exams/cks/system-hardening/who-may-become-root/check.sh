as_porter() { ssh worker sudo runuser -u porter -- "$@"; }
one_command_left() {
  local rights
  rights=$(ssh worker sudo -l -U porter | sed -n '/may run/,$p' | tail -n +2 | sed 's/^ *//')
  # One line, for root or for all users, without a password, and with nothing after "kubelet"
  [[ $rights =~ ^\((root|ALL)( : (root|ALL))?\)\ NOPASSWD:\ /usr/bin/systemctl\ is-active\ kubelet$ ]] ||
    { printf '%s\n' "porter may do this:" "${rights:-nothing}"; return 1; }
}
still_sees_the_kubelet() {
  one_command_left
  prints '^active$' as_porter sudo -n /usr/bin/systemctl is-active kubelet
}
only_one_root() {
  prints '^root *$' ssh worker "awk -F: '\$3 == 0 { printf \"%s \", \$1 }' /etc/passwd"
  kubectl wait node --all --for=condition=Ready --timeout=2s
}

check 3 "The account porter may not do anything else as root" one_command_left
check 2 "It can still look at the state of the kubelet" still_sees_the_kubelet
check 2 "Only root has the user number 0" only_one_root
