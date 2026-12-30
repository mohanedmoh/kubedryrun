cd /opt/course/boathouse || exit
work=$(mktemp -d)
new_key=(-newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc)
openssl req -x509 "${new_key[@]}" -subj "/CN=Harbour office" -days 3650 -keyout "$work/ca.key" -out ca.crt
sign() { # <file> <host> <how long it is valid>
  openssl req -new "${new_key[@]}" -subj "/CN=$2" -keyout "$1.key" -out "$work/$1.csr"
  openssl x509 -req -in "$work/$1.csr" -CA ca.crt -CAkey "$work/ca.key" \
    -extfile <(echo "subjectAltName=DNS:$2") "${@:3}" -out "$1.crt"
}
sign first boathouse.example.com -days 365
sign second boathouse.localhost -not_before 20240101000000Z -not_after 20250101000000Z
sign third boathouse.localhost -days 365
chown candidate:candidate ./*
rm -r "$work"
