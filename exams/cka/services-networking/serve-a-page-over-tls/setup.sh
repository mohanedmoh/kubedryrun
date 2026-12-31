cd /opt/course/courthouse || exit
key="-newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc"
# shellcheck disable=SC2086 # several options
openssl req -x509 $key -keyout ca.key -out ca.crt -days 90 -subj "/CN=Justice CA"
# shellcheck disable=SC2086
openssl req -x509 $key -keyout courthouse.key -out courthouse.crt -days 60 -subj /CN=courthouse.localhost \
  -addext subjectAltName=DNS:courthouse.localhost -addext basicConstraints=critical,CA:false -CA ca.crt -CAkey ca.key
rm ca.key
chown candidate:candidate ./*
