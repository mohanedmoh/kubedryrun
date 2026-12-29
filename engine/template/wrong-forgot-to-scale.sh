# A common mistake. The checks must notice it.
kubectl -n NAMESPACE set image deployment/web nginx=nginx:1.29-alpine
