helm -n garden get values seeds -o yaml > /opt/course/garden/seeds.yaml
echo 'replicas: 3' >> /opt/course/garden/seeds.yaml
helm -n garden upgrade seeds /opt/course/garden/shop -f /opt/course/garden/seeds.yaml
helm -n garden uninstall tools
kubectl -n garden rollout status deployment seeds --timeout=60s
