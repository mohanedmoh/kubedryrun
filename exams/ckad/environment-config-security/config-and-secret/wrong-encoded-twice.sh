# "kubectl create secret" encodes the value itself, so this one is encoded twice.
kubectl -n theatre create configmap stage --from-literal=LANGUAGE=italian
kubectl -n theatre create secret generic box-office --from-literal=password="$(printf mercutio-42 | base64)"
