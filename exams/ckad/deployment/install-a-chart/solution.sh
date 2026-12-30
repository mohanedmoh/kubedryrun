helm show values /opt/course/campsite/tents > /opt/course/campsite/values.yaml
helm -n campsite install summer /opt/course/campsite/tents --set replicas=2 --set season="summer 2027"
# The state "pending-install" means that an installation has begun and not finished. Older versions of Helm only list it with --pending
helm -n campsite list --pending
helm -n campsite uninstall winter
kubectl -n campsite rollout status deployment summer --timeout=60s
