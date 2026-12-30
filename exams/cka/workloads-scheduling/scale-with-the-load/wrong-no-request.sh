# 60 percent of what? Without a request, the autoscaler cannot work.
kubectl -n bistro autoscale deployment kitchen --min=2 --max=5 --cpu=60%
kubectl -n bistro patch hpa kitchen --patch '
spec:
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 30
'
