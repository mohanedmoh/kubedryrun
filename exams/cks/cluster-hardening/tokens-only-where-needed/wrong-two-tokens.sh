# The courier has the new token, but also still the one for the API server. And the new one is for nobody in particular.
kubectl -n letterbox patch serviceaccount default --patch='{"automountServiceAccountToken": false}'
kubectl -n letterbox patch deployment sorter --patch='{"spec": {"template": {"spec": {"automountServiceAccountToken": false}}}}'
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
              expirationSeconds: 3600
'
kubectl -n letterbox rollout status deployment sorter --timeout=60s
kubectl -n letterbox rollout status deployment courier --timeout=60s
