stored() { # <Secret>: what etcd has for it
  etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
    get "/registry/secrets/crypt/$1" --print-value-only | tr -d '\0'
}
encrypted() {
  stored "$1" | grep -qa '^k8s:enc:secretbox:' || { echo "etcd has the Secret $1 as it is"; return 1; }
}
new_ones_are_encrypted() {
  local name code=0
  name=probe-$RANDOM$RANDOM
  kubectl create secret generic $name --from-literal=a=b
  encrypted $name || code=1
  kubectl delete secret $name > /dev/null
  return $code
}
only_for_root() {
  local file=/etc/kubernetes/enc/config.yaml
  yq -e '.resources[].providers[].secretbox.keys[].secret' $file > /dev/null || { echo "There is no key for secretbox in $file"; return 1; }
  prints '^root [46]00$' stat -c '%U %a' $file
}
the_old_one_too() {
  encrypted relic
  prints '^under the third stone$' kubectl get secret relic -o go-template='{{.data.place | base64decode}}'
}
all_can_be_read() {
  new_ones_are_encrypted
  prints '^left behind in 1482$' kubectl get secret parchment -o go-template='{{.data.text | base64decode}}'
}

WITHIN=60 check 3 "New Secrets are encrypted in etcd" new_ones_are_encrypted
check 2 "The Secret relic is encrypted too, and says the same as before" the_old_one_too
check 2 "Secrets from before can still be read" all_can_be_read
check 1 "Only root can read the file with the key" only_for_root
