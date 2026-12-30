for pod in clients/reader clients/other partners/reader; do
  until kubectl -n "citadel-${pod%/*}" get serviceaccount default 2>/dev/null; do sleep 0.1; done
  kubectl -n "citadel-${pod%/*}" run "${pod#*/}" --image=busybox:1.37 --labels="role=${pod#*/}" -- sleep infinity
done
kubectl -n citadel-clients wait pod --all --for=condition=Ready --timeout=60s
kubectl -n citadel-partners wait pod --all --for=condition=Ready --timeout=60s
