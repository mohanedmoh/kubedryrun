sorts_letters() {
  ready deployment/sorter
  prints 'sorting letters for the north' kubectl logs deployment/sorter
  prints 'fatal: REGION is not set' kubectl get deployment sorter -o jsonpath='{..containers[0].command}'
}
from_the_config_map() {
  sorts_letters
  prints 'sorter-settings' kubectl get deployment sorter -o jsonpath='{..containers[0].env}{..containers[0].envFrom}'
}

check 2 "The error message was saved" grep -F "fatal: REGION is not set" /opt/course/postoffice/error.txt
check 2 "The Deployment runs its original command" sorts_letters
check 2 "The value comes from the ConfigMap" from_the_config_map
