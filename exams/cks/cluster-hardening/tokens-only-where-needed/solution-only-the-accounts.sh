# It is enough to change the accounts, if the Pods are made again after that
for account in sorter courier default; do
  kubectl -n mailroom patch serviceaccount $account --patch='{"automountServiceAccountToken": false}'
done
kubectl -n mailroom rollout restart deployment sorter
kubectl -n mailroom patch deployment courier --patch='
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
kubectl -n mailroom rollout status deployment sorter --timeout=60s
kubectl -n mailroom rollout status deployment courier --timeout=60s
