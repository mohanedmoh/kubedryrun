kubectl -n bistro set resources deployment kitchen --requests=cpu=50m
kubectl -n bistro autoscale deployment kitchen --min=2 --max=5 --cpu=60%
# In the exam, kubectl edit does the same
kubectl -n bistro patch hpa kitchen --patch '
spec:
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 30
'
