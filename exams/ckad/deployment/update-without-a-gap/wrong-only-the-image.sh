kubectl -n jetty set image deployment/ferry ferry=nginx:1.29-alpine
kubectl -n jetty rollout status deployment ferry --timeout=90s
