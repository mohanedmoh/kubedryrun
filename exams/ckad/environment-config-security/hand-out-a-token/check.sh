# Asks the API server whose token this is
owner() {
  jq -n --rawfile token /opt/course/hospital/token.txt \
    '{apiVersion: "authentication.k8s.io/v1", kind: "TokenReview", spec: {token: ($token | rtrimstr("\n"))}}' |
    kubectl create -o jsonpath='{.status.user.username}' -f -
}
hours() {
  jq -rR 'split(".")[1] | gsub("-"; "+") | gsub("_"; "/") | @base64d | fromjson | (.exp - .iat) / 3600' /opt/course/hospital/token.txt
}
token_is_right() {
  prints '^system:serviceaccount:hospital:doctor$' owner
  prints '^8$' hours
}
no_token() {
  ready deployment/radio
  must_fail kubectl exec deployment/radio -- ls /var/run/secrets/kubernetes.io/serviceaccount/token
}

check 3 "The token belongs to the ServiceAccount doctor and is valid for 8 hours" token_is_right
check 2 "The Pods of radio have no token" no_token
