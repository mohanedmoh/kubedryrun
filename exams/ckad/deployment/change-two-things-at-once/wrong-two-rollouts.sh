# Without a pause, every change replaces all Pods.
kubectl -n laundry set image deployment machines nginx=nginx:1.29-alpine
kubectl -n laundry rollout status deployment machines --timeout=60s
kubectl -n laundry set env deployment machines PROGRAM=wool
kubectl -n laundry annotate deployment machines kubernetes.io/change-cause="the wool program"
kubectl -n laundry rollout status deployment machines --timeout=60s
