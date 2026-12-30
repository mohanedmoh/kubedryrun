# The port is free, but next time somebody has to do it by hand again.
kubectl -n orchestra scale deployment rehearsal --replicas=0
kubectl -n orchestra rollout status deployment concert --timeout=60s
