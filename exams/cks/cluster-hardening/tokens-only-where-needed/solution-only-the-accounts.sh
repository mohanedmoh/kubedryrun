# It is enough to change the accounts, if the Pods are made again after that
for account in sorter courier default; do
  kubectl -n letterbox patch serviceaccount $account --patch='{"automountServiceAccountToken": false}'
done
kubectl -n letterbox rollout restart deployment sorter
kubectl -n letterbox patch deployment courier --patch='
spec:
  template:
    spec:
      containers:
      - name: courier
        volumeMounts:
        - name: parcel
          mountPath: /var/run/secrets/parcel
      volumes:
      - name: parcel
        projected:
          sources:
          - serviceAccountToken:
              path: token
              audience: parcel-desk
              expirationSeconds: 3600
'
kubectl -n letterbox rollout status deployment sorter --timeout=60s
kubectl -n letterbox rollout status deployment courier --timeout=60s
