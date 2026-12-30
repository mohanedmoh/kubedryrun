# Nothing is rolled out as long as the Deployment is paused.
kubectl -n laundry rollout pause deployment machines
kubectl -n laundry set image deployment machines nginx=nginx:1.29-alpine
kubectl -n laundry set env deployment machines PROGRAM=wool
kubectl -n laundry annotate deployment machines kubernetes.io/change-cause="the wool program"
