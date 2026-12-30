# Now the two others refuse the requests.
kubectl -n jazzclub patch service tickets --patch '{"spec": {"ports": [{"port": 80, "targetPort": 8000}]}}'
