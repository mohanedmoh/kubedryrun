kubectl -n radio get endpointslices -l kubernetes.io/service-name=stream
kubectl -n radio get pods --show-labels
kubectl -n radio patch service stream --type=merge -p '
spec:
  selector: {app: stream, tier: frontend}
  ports:
  - port: 8000
    targetPort: 80
'
