# 200m for each Pod is more than 300m for all of them, so only one Pod starts.
kubectl -n nursery set resources deployment plants --requests=cpu=200m,memory=64Mi --limits=memory=128Mi
