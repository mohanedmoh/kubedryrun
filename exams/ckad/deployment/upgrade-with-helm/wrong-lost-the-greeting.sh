# As soon as one value is given, Helm takes all the others from the chart again.
helm -n garden upgrade seeds /opt/course/garden/shop --set replicas=3
helm -n garden uninstall tools
kubectl -n garden rollout status deployment seeds --timeout=60s
