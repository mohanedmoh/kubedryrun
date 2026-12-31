old_tariff() { prints '^\s*(TARIFF=)?night-2\.40\s*$' cat /opt/course/taxi/old-tariff.txt; } # lint: not in the question
new_tariff() {
  ready deployment/meter
  prints '^winter-2\.75$' kubectl exec deployment/meter -- wget -qO- -T2 127.0.0.1:8080 # lint: not in the question
  field configmap/rates '{.data.TARIFF}' winter-2.75
  prints '"rates"' kubectl get deployment meter -o jsonpath='{.spec.template.spec.containers[0]}'
}

check 2 "The file has the old tariff" old_tariff
check 3 "The Pod gets the new one from the ConfigMap" new_tariff
