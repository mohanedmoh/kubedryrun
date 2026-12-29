# The role "view" can read much more than Pods.
kubectl -n airport create serviceaccount board
kubectl -n airport create rolebinding board-reads-pods --clusterrole=view --serviceaccount=airport:board
kubectl -n airport set serviceaccount deployment board board
kubectl -n airport rollout status deployment board --timeout=60s
