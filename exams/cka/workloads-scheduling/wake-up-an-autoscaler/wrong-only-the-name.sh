# There are two Pods now, but without a request the autoscaler still does not know the load.
kubectl -n gymnasium patch hpa treadmills --patch '{"spec": {"scaleTargetRef": {"name": "treadmills"}}}'
