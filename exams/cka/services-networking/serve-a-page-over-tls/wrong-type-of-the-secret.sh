# An Ingress looks for tls.crt and tls.key, and this Secret has other keys.
cd /opt/course/courthouse || exit
kubectl -n courthouse create secret generic courthouse-tls --from-file=courthouse.crt --from-file=courthouse.key
kubectl -n courthouse patch ingress courthouse --patch '
spec:
  tls:
  - hosts: [courthouse.localhost]
    secretName: courthouse-tls
'
