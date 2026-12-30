opens_without_a_warning() {
  prints 'Boat trips' curl -sS --max-time 3 --cacert /opt/course/boathouse/ca.crt https://boathouse.localhost
}
leads_to_https() {
  prints '^30[1278] https://boathouse.localhost/?$' \
    curl -sS --max-time 3 -o /dev/null -w '%{http_code} %{redirect_url}\n' http://boathouse.localhost
}

check 1 "The Secret boathouse-tls has the type for TLS" field secret/boathouse-tls '{.type}' kubernetes.io/tls
check 4 "The website has a certificate that is valid" opens_without_a_warning
check 2 "HTTP leads to HTTPS" leads_to_https
