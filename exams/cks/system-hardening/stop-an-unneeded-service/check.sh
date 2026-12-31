closed() {
  prints '^kubelet is there$' ssh worker 'ss -tln | grep -q :10250 && echo "kubelet is there"'
  prints '^closed$' ssh worker 'ss -tln | grep -q :7777 && echo open || echo closed'
}
units_are_gone() {
  prints '^nothing$' ssh worker 'find /etc/systemd /run/systemd/system -name "foghorn*" | grep . || echo nothing'
}
program_is_gone() {
  prints '^gone$' ssh worker '[ -e /usr/local/bin/foghorn ] && echo "/usr/local/bin/foghorn is still there" || echo gone'
  kubectl wait node --all --for=condition=Ready --timeout=2s
}

check 3 "Nothing answers on port 7777 any more" closed
check 2 "No file of its units is left to open it again" units_are_gone
check 1 "The program is gone, and the node is ready" program_is_gone
