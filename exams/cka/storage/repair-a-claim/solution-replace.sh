# --force deletes the claim and creates it again from the changed file
kubectl -n windmill get pvc grain -o yaml > grain.yaml
sed -i 's/ReadWriteMany/ReadWriteOnce/; s/200Mi/50Mi/' grain.yaml
kubectl replace --force -f grain.yaml
kubectl -n windmill rollout status deployment mill --timeout=60s
