# Only the Pod still knows the old value, so ask it before anything else
kubectl -n taxi exec deployment/meter -- wget -qO- 127.0.0.1:8080 > /opt/course/taxi/old-tariff.txt
cat /opt/course/taxi/old-tariff.txt

# A change of a ConfigMap does not reach the variables of a Pod. A new Pod reads it again
kubectl -n taxi rollout restart deployment meter
kubectl -n taxi rollout status deployment meter --timeout=60s
