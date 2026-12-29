kubectl -n airport create serviceaccount board
kubectl -n airport create role pod-reader --verb=get,list --resource=pods
kubectl -n airport create rolebinding board-reads-pods --role=pod-reader --serviceaccount=airport:board
kubectl -n airport set serviceaccount deployment board board
kubectl -n airport rollout status deployment board --timeout=60s
