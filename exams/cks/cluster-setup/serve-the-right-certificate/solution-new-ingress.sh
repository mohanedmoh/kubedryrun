kubectl -n boathouse create secret tls boathouse-tls \
  --cert=/opt/course/boathouse/third.crt --key=/opt/course/boathouse/third.key
kubectl -n boathouse delete ingress tours
kubectl -n boathouse create ingress tours --class=nginx --rule="boathouse.localhost/*=tours:80,tls=boathouse-tls" \
  --annotation=nginx.ingress.kubernetes.io/force-ssl-redirect=true
