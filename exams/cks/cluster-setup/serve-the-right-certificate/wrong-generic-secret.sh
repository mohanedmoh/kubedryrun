# The keys have the right names, but the type of this Secret is "Opaque".
kubectl -n boathouse create secret generic boathouse-tls \
  --from-file=tls.crt=/opt/course/boathouse/third.crt --from-file=tls.key=/opt/course/boathouse/third.key
kubectl -n boathouse patch ingress tours --type=merge \
  --patch '{"spec": {"tls": [{"hosts": ["boathouse.localhost"], "secretName": "boathouse-tls"}]}}'
kubectl -n boathouse annotate ingress tours nginx.ingress.kubernetes.io/ssl-redirect-
