language() {
  ready deployment/website
  prints '^italian$' kubectl exec deployment/website -- printenv LANGUAGE
  prints '"stage"' kubectl get deployment website -o jsonpath='{..containers[0].env}{..containers[0].envFrom}'
}
password() {
  ready deployment/website
  prints '^mercutio-42$' kubectl exec deployment/website -- cat /etc/box-office/password
  prints '"box-office"' kubectl get deployment website -o jsonpath='{.spec.template.spec.volumes}'
}
decoded() { kubectl get secret box-office -o jsonpath='{.data.password}' | base64 -d; }

check 1 "The ConfigMap stage has the language" field configmap/stage '{.data.LANGUAGE}' italian
check 1 "The Secret box-office has the password" prints '^mercutio-42$' decoded
check 2 "The container gets the language from the ConfigMap" language
check 2 "The container gets the password from the Secret" password
