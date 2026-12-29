kubectl -n theatre create configmap stage --from-literal=LANGUAGE=italian
kubectl -n theatre create secret generic box-office --from-literal=password=mercutio-42
kubectl -n theatre patch deployment website --patch-file=/dev/stdin <<'YAML'
spec:
  template:
    spec:
      containers:
      - name: website
        envFrom:
        - configMapRef:
            name: stage
        volumeMounts:
        - name: password
          mountPath: /etc/box-office
      volumes:
      - name: password
        projected:
          sources:
          - secret:
              name: box-office
YAML
