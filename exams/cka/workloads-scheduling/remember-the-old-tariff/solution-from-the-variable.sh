# As long as the container runs, its variable has the old value too.
kubectl -n taxi exec deployment/meter -- printenv TARIFF > /opt/course/taxi/old-tariff.txt
kubectl -n taxi delete pod -l app=meter
kubectl -n taxi rollout status deployment meter --timeout=60s
