closed() {
  prints '^kubelet is there$' ssh worker 'ss -tln | grep -q :10250 && echo "kubelet is there"'
  prints '^closed$' ssh worker 'ss -tln | grep -q :7777 && echo open || echo closed'
}
stays_closed() {
  closed
  prints '^nothing$' ssh worker 'find /etc/systemd /run/systemd/system -name "foghorn*" | grep . || echo nothing'
}
program_is_gone() {
  stays_closed
  prints '^gone$' ssh worker '[ -e /usr/local/bin/foghorn ] && echo "/usr/local/bin/foghorn is still there" || echo gone'
  kubectl wait node --all --for=condition=Ready --timeout=2s
}

check 3 "Nothing answers on port 7777 any more" closed
check 2 "The units are gone, so the port stays closed" stays_closed
check 1 "The program is gone too, and the node is ready" program_is_gone
