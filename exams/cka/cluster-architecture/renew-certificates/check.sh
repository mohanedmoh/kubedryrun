cd /etc/kubernetes || exit

ends() { date -u -d "$1" +%Y-%m-%dT%H:%M; }
# kubeadm prints no seconds and the time zone at the end
old_end() {
  local old found
  old=$(cat /var/lib/kubedryrun/ends)
  found=$(grep -oE '[A-Z][a-z]{2} +[0-9]{1,2},? +[0-9:, ]+.*(GMT|UTC)' /opt/course/clockwork/ends.txt | head -n 1)
  [[ $(ends "${found//,/}") == "$(ends "$old")" ]] || { echo "'$found' is not the end of the old certificate"; return 1; }
}
# Their dates do not tell, because kubeadm lets a new certificate begin five minutes ago
all_are_new() {
  local file same
  same=$(sha256sum --check /var/lib/kubedryrun/certificates 2>/dev/null) || true
  for file in pki/{apiserver,apiserver-kubelet-client,apiserver-etcd-client,front-proxy-client}.crt \
    pki/etcd/{server,peer,healthcheck-client}.crt ./{admin,controller-manager,scheduler}.conf; do
    [[ -s $file ]] || { echo "/etc/kubernetes/$file is missing"; return 1; }
    ! grep -qx "$file: OK" <<< "$same" || { echo "$file still has the old certificate"; return 1; }
  done
}
# Not every program notices a new file, so kubeadm asks for a restart of all four. Who is younger than the file has read it
is_used() {
  local program file started
  all_are_new
  while read -r program file; do
    started=$(crictl ps --name "^$program\$" --output json | jq '[.containers[].createdAt | tonumber / 1e9] | max // 0 | floor')
    ((started)) || { echo "$program is not running"; return 1; }
    ((started >= $(stat -c %Y "$file"))) || { echo "$program has been running since before $file was renewed"; return 1; }
  done <<< 'kube-apiserver pki/apiserver.crt
etcd pki/etcd/server.crt
kube-controller-manager controller-manager.conf
kube-scheduler scheduler.conf'
  kubectl get --raw=/readyz
}

check 1 "The end of the old certificate" old_end
check 3 "The certificates are new" all_are_new
WITHIN=60 check 3 "All four programs use the new ones" is_used
