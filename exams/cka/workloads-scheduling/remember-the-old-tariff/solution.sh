# A variable is set when the container starts, so only the Pod still knows the old value
kubectl -n taxi exec deployment/meter -- printenv TARIFF > /opt/course/taxi/old-tariff.txt
cat /opt/course/taxi/old-tariff.txt

kubectl -n taxi rollout restart deployment meter
kubectl -n taxi rollout status deployment meter --timeout=60s
