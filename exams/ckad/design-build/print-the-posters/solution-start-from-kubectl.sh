# kubectl writes the first part, and yq adds the numbers
# shellcheck disable=SC2016 # the shell in the Pod expands it
kubectl -n printshop create job posters --image=busybox:1.37 --dry-run=client -o yaml -- sh -c 'echo "one poster from $HOSTNAME"' |
  yq '.spec += {"completions": 6, "parallelism": 3, "backoffLimit": 2, "activeDeadlineSeconds": 90}' |
  kubectl apply -f -
kubectl -n printshop create job stamps-now --from=cronjob/stamps
kubectl -n printshop wait job/posters job/stamps-now --for=condition=Complete --timeout=60s
