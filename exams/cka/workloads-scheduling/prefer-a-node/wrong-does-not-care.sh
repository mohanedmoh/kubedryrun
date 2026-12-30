# The Pods start, but they no longer prefer anything.
kubectl create priorityclass newsroom-urgent --value=1000
kubectl -n newsroom patch deployment press --patch '
spec:
  template:
    spec:
      priorityClassName: newsroom-urgent
      nodeSelector: null
'
kubectl -n newsroom rollout status deployment press --timeout=60s
