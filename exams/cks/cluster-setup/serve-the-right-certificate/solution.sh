cd /opt/course/boathouse || exit
for file in first second third; do
  openssl x509 -in $file.crt -noout -subject -enddate -ext subjectAltName
done
# The first one has another name in it, and the second one is out of date
kubectl -n boathouse create secret tls boathouse-tls --cert=third.crt --key=third.key

# "kubectl edit ingress tours" does the same. The last dash removes the annotation that turns the redirect off
kubectl -n boathouse patch ingress tours --type=merge \
  --patch '{"spec": {"tls": [{"hosts": ["boathouse.localhost"], "secretName": "boathouse-tls"}]}}'
kubectl -n boathouse annotate ingress tours nginx.ingress.kubernetes.io/ssl-redirect-
