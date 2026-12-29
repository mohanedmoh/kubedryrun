kubectl -n theatre create configmap stage --from-literal=LANGUAGE=italian
kubectl -n theatre create secret generic box-office --from-literal=password=mercutio-42
kubectl -n theatre patch deployment website --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: website
        env:
        - name: LANGUAGE
          valueFrom:
            configMapKeyRef:
              name: stage
              key: LANGUAGE
        volumeMounts:
        - name: box-office
          mountPath: /etc/box-office
          readOnly: true
      volumes:
      - name: box-office
        secret:
          secretName: box-office
YAML
