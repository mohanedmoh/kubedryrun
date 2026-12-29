helm -n garden get values seeds
helm -n garden upgrade seeds /opt/course/garden/shop --reuse-values --set replicas=3
helm -n garden uninstall tools
kubectl -n garden rollout status deployment seeds --timeout=60s
