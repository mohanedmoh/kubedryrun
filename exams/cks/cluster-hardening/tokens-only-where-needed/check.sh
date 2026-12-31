api_token=/var/run/secrets/kubernetes.io/serviceaccount/token
sorter_has_none() {
  ready deployment/sorter
  field deployment/sorter '{.spec.template.spec.serviceAccountName}' sorter
  field deployment/sorter '{.status.readyReplicas}' 2
  must_fail kubectl exec deployment/sorter -- test -e $api_token
}
# Asks the API server what a new Pod would look like, without creating it
new_pods_get_none() {
  kubectl run probe --image=busybox:1.37 --dry-run=server -o json |
    jq -e '[.spec.volumes[]? | select(any(.projected.sources[]?; .serviceAccountToken))] == []' ||
    { echo "A new Pod still gets a token"; return 1; }
}
courier_has_the_right_one() {
  ready deployment/courier
  must_fail kubectl exec deployment/courier -- test -e $api_token
  # The second part of a token is JSON in base64
  kubectl exec deployment/courier -- cat /var/run/secrets/parcel/token | jq -eR '
    split(".")[1] | gsub("-"; "+") | gsub("_"; "/") | @base64d | fromjson | .aud == ["parcel-desk"] and .exp - .iat == 3600' ||
    { echo "The token has another audience, or is valid for another time"; return 1; }
}

check 2 "The Pods of sorter have no token" sorter_has_none
check 2 "New Pods without a ServiceAccount of their own get no token" new_pods_get_none
check 3 "The courier has only the token for the parcel desk" courier_has_the_right_one
