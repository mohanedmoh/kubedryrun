# The first line that "mount" shows is the root filesystem. "ro" means read-only
read_only() { # <container> <directories that nobody may write to>
  local directory
  ready deployment/anvil
  prints ' on / type [^ ]+ \(ro,' kubectl exec deployment/anvil -c "$1" -- mount
  for directory in "${@:2}"; do
    must_fail kubectl exec deployment/anvil -c "$1" -- touch "$directory/probe"
  done
}
both_work() {
  read_only web /
  read_only clock /
  kubectl exec deployment/anvil -c clock -- sh -c 'find /data/time -mmin -1 | grep -q .'
  prints 'Welcome to nginx' curl -s --max-time 2 "http://$(kubectl get service anvil -o jsonpath='{.spec.clusterIP}')"
}

check 2 "Nobody can change files in the container web" read_only web /etc/nginx /usr/share/nginx/html /usr/sbin /tmp
check 1 "Nobody can change files in the container clock" read_only clock /bin /etc /tmp
check 2 "Both programs still work" both_work
