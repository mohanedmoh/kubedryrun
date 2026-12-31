folder=/opt/course/embassy

# Kubernetes deletes an approved request after an hour, so only the certificate counts
is_signed() {
  openssl verify -CAfile /etc/kubernetes/pki/ca.crt "$folder/noor.crt"
  prints 'CN ?= ?noor$' openssl x509 -in "$folder/noor.crt" -noout -subject
  [[ $(openssl x509 -in "$folder/noor.crt" -noout -pubkey) == "$(openssl pkey -in "$folder/noor.key" -pubout)" ]] ||
    { echo "the certificate does not belong to noor.key"; return 1; }
}
may() { kubectl auth can-i --as=noor "$@"; }
only_deployments() {
  may get deployments
  may list deployments
  may create deployments
  must_fail may delete deployments
  must_fail may update deployments
  must_fail may list pods
  must_fail may get secrets
  must_fail may list deployments -n default
}
as_noor() { kubectl --kubeconfig="$folder/noor.kubeconfig" "$@"; }
works_elsewhere() {
  as_noor config view --raw --minify --output=json | jq -e '
    (.clusters[0].cluster | has("certificate-authority-data")) and
    (.users[0].user | has("client-certificate-data") and has("client-key-data"))' ||
    { echo "The file must contain the certificates and the key, not only their paths"; return 1; }
  prints '^noor$' as_noor auth whoami --output=jsonpath='{.status.userInfo.username}'
  prints '^deployment.apps/passports$' as_noor get deployments --output=name
}

check 2 "The cluster has signed the certificate of Noor" is_signed
check 3 "Noor may get, list and create Deployments here, and nothing else" only_deployments
check 3 "The kubeconfig works on another computer" works_elsewhere
