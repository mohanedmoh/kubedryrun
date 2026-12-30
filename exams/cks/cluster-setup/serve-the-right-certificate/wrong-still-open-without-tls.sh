# HTTPS is right, but the annotation still lets everybody stay on HTTP.
kubectl -n boathouse create secret tls boathouse-tls \
  --cert=/opt/course/boathouse/third.crt --key=/opt/course/boathouse/third.key
kubectl -n boathouse patch ingress tours --type=merge \
  --patch '{"spec": {"tls": [{"hosts": ["boathouse.localhost"], "secretName": "boathouse-tls"}]}}'
