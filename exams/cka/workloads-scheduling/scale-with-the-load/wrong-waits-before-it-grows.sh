kubectl -n bistro set resources deployment kitchen --requests=cpu=50m
kubectl -n bistro autoscale deployment kitchen --min=2 --max=5 --cpu=60%
kubectl -n bistro patch hpa kitchen --patch '
spec:
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 30
'
