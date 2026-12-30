# The next change of the ConfigMap would not reach the Pod any more.
kubectl -n taxi exec deployment/meter -- printenv TARIFF > /opt/course/taxi/old-tariff.txt
kubectl -n taxi set env deployment/meter TARIFF=winter-2.75
