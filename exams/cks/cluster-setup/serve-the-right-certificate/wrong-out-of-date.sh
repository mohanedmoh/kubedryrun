# The name fits, but this certificate ended years ago.
kubectl -n boathouse create secret tls boathouse-tls \
  --cert=/opt/course/boathouse/second.crt --key=/opt/course/boathouse/second.key
kubectl -n boathouse patch ingress tours --type=merge \
  --patch '{"spec": {"tls": [{"hosts": ["boathouse.localhost"], "secretName": "boathouse-tls"}]}}'
kubectl -n boathouse annotate ingress tours nginx.ingress.kubernetes.io/ssl-redirect-
