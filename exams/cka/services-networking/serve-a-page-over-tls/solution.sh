cd /opt/course/courthouse || exit
kubectl -n courthouse create secret tls courthouse-tls --cert=courthouse.crt --key=courthouse.key

# In the exam, kubectl edit does the same
kubectl -n courthouse patch ingress courthouse --patch '
spec:
  tls:
  - hosts: [courthouse.localhost]
    secretName: courthouse-tls
'
