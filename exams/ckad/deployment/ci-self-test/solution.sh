# Wrong on purpose: it forgets to scale, so one check must fail.
kubectl -n ci-self-test set image deployment/web nginx=nginx:1.29-alpine
