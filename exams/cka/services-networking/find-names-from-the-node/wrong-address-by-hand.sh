# This breaks as soon as the Service gets another address.
address=$(kubectl -n monastery get service scrolls -o jsonpath='{.spec.clusterIP}')
kubectl -n monastery patch deployment scribe --patch "
spec:
  template:
    spec:
      hostAliases:
      - ip: $address
        hostnames: [scrolls]
"
kubectl -n monastery rollout status deployment scribe --timeout=60s
