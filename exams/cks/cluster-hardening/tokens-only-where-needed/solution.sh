# The setting on a ServiceAccount counts for its Pods from now on. A change in the Pod template also makes new Pods
kubectl -n letterbox patch serviceaccount sorter --patch='{"automountServiceAccountToken": false}'
kubectl -n letterbox patch serviceaccount default --patch='{"automountServiceAccountToken": false}'
kubectl -n letterbox patch deployment sorter --patch='{"spec": {"template": {"spec": {"automountServiceAccountToken": false}}}}'

kubectl -n letterbox patch deployment courier --patch='
spec:
  template:
    spec:
      automountServiceAccountToken: false
      containers:
      - name: courier
        volumeMounts:
        - name: parcel
          mountPath: /var/run/secrets/parcel
          readOnly: true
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
