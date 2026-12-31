# With the old Pod, the old value is gone for ever.
kubectl -n taxi rollout restart deployment meter
kubectl -n taxi rollout status deployment meter --timeout=60s
kubectl -n taxi exec deployment/meter -- printenv TARIFF > /opt/course/taxi/old-tariff.txt
