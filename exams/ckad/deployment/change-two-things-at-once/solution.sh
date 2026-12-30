kubectl -n laundry rollout pause deployment machines
kubectl -n laundry set image deployment machines nginx=nginx:1.29-alpine
kubectl -n laundry set env deployment machines PROGRAM=wool
# The history shows this annotation. There is no command of its own for it
kubectl -n laundry annotate deployment machines kubernetes.io/change-cause="the wool program"
kubectl -n laundry rollout resume deployment machines
kubectl -n laundry rollout status deployment machines --timeout=60s
