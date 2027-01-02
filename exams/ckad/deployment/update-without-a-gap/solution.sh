kubectl -n jetty patch deployment ferry --patch '
spec:
  strategy:
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
'
kubectl -n jetty set image deployment/ferry ferry=nginx:1.29-alpine
kubectl -n jetty rollout status deployment ferry --timeout=90s
