kubectl -n airport create serviceaccount board
kubectl create clusterrole airport-pod-reader --verb=get,list --resource=pods
kubectl create clusterrolebinding airport-board --clusterrole=airport-pod-reader --serviceaccount=airport:board
kubectl -n airport set serviceaccount deployment board board
kubectl -n airport rollout status deployment board --timeout=60s
