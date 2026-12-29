# The container sees the right language, but it was typed into the Deployment.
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
          value: italian
        volumeMounts:
        - name: box-office
          mountPath: /etc/box-office
      volumes:
      - name: box-office
        secret:
          secretName: box-office
YAML
