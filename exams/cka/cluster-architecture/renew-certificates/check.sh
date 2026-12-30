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
  local file old
  old=$(sha256sum --check /var/lib/kubedryrun/certificates 2>/dev/null) || true
  for file in apiserver apiserver-kubelet-client apiserver-etcd-client front-proxy-client etcd/server etcd/peer etcd/healthcheck-client; do
    openssl x509 -in "/etc/kubernetes/pki/$file.crt" -noout -checkend 0
    ! grep -qx "/etc/kubernetes/pki/$file.crt: OK" <<< "$old" || { echo "$file.crt is still the old one"; return 1; }
  done
}
is_used() {
  local file served
  all_are_new
  file=$(openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -serial)
  served=$(openssl s_client -connect 127.0.0.1:6443 </dev/null 2>/dev/null | openssl x509 -noout -serial)
  [[ $file == "$served" ]] || { echo "the API server still uses its old certificate"; return 1; }
  kubectl get --raw=/readyz
}

check 1 "The end of the old certificate" old_end
check 3 "The certificates are new" all_are_new
WITHIN=60 check 3 "The API server uses the new one" is_used
