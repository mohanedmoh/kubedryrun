# Two Pods, but the autoscaler does nothing.
kubectl -n gymnasium set resources deployment treadmills --requests=cpu=40m
kubectl -n gymnasium scale deployment treadmills --replicas=2
