# FailedGetScale: deployments.apps "treadmill" not found
kubectl -n gymnasium describe hpa treadmills
kubectl -n gymnasium patch hpa treadmills --patch '{"spec": {"scaleTargetRef": {"name": "treadmills"}}}'

# After that: missing request for cpu in container httpd
kubectl -n gymnasium set resources deployment treadmills --requests=cpu=40m
