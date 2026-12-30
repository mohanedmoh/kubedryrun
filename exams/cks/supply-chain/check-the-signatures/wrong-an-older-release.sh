cd /opt/course/courthouse || exit
printf '%s\n' gavel-1.6.yaml gavel-1.7.yaml gavel-1.8.yaml > refused.txt
kubectl apply -f gavel-1.4.yaml
kubectl -n courthouse rollout status deployment gavel --timeout=60s
