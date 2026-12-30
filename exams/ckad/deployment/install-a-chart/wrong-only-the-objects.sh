# The objects are gone, but Helm still knows the release.
helm show values /opt/course/campsite/tents > /opt/course/campsite/values.yaml
helm -n campsite install summer /opt/course/campsite/tents --set replicas=2 --set season="summer 2027"
kubectl -n campsite delete deployment/winter configmap/winter-sign
kubectl -n campsite rollout status deployment summer --timeout=60s
