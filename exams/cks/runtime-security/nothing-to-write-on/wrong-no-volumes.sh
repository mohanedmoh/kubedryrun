# Neither program can start any more. The old Pod stays, because the new one never gets ready.
kubectl -n smithy patch deployment anvil --patch='
spec:
  template:
    spec:
      containers:
      - name: web
        securityContext:
          readOnlyRootFilesystem: true
      - name: clock
        securityContext:
          readOnlyRootFilesystem: true
'
