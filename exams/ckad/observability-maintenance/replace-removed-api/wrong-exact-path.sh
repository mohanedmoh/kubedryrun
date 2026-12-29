# The old version of the API matched every path that starts with "/".
sed -i 's|apps/v1beta2|apps/v1|; s|networking.k8s.io/v1beta1|networking.k8s.io/v1|' /opt/course/marina/app.yaml
sed -i 's|^\( *\)serviceName: ferries|\1service: {name: ferries, port: {number: 80}}|; /servicePort/d' /opt/course/marina/app.yaml
sed -i 's|^\( *\)- path: /$|&\n\1  pathType: Exact|' /opt/course/marina/app.yaml
kubectl -n marina apply -f /opt/course/marina/app.yaml
kubectl -n marina rollout status deployment ferries --timeout=60s
