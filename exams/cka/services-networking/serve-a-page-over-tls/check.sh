folder=/opt/course/courthouse

secret_is_right() {
  field secret/courthouse-tls '{.type}' kubernetes.io/tls # lint: not in the question
  [[ $(kubectl get secret courthouse-tls -o jsonpath='{.data.tls\.crt}' | base64 -d) == "$(<$folder/courthouse.crt)" ]] ||
    { echo "the Secret has another certificate"; return 1; }
}
page_opens() {
  prints 'court is in session' curl -s --show-error --max-time 2 --cacert $folder/ca.crt https://courthouse.localhost
}

check 2 "The Secret has the certificate and the right type" secret_is_right
check 3 "The page opens over HTTPS, with this certificate" page_opens
