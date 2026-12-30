value() { kubectl get secret door-2027 -o jsonpath="{.data.$1}" | base64 -d; }
new_secret() {
  prints '^marguerite$' value user
  prints '^8817$' value code
  field secret/door-2027 '{.immutable}' true
}
application_uses_it() {
  ready deployment/safe
  prints '^marguerite$' kubectl exec deployment/safe -- printenv DOOR_USER
  prints '^8817$' kubectl exec deployment/safe -- printenv DOOR_CODE
  prints '"door-2027"' kubectl get deployment safe -o jsonpath='{..containers[0].env}{..containers[0].envFrom}'
}
old_one_is_gone() {
  application_uses_it
  must_fail kubectl get secret door
}

check 2 "The new Secret has both values and is immutable" new_secret
check 3 "The container gets both values from it" application_uses_it
check 1 "The old Secret is gone" old_one_is_gone
