# Starts from your own file and keeps only the token
cd /opt/course/mailroom || exit
token=$(yq '.users[] | select(.name == "courier") | .user.token' courier.kubeconfig)
kubectl config view --raw --minify --flatten > new.kubeconfig
token=$token yq -i '
  .users = [{"name": "courier", "user": {"token": strenv(token)}}] |
  .contexts[0].context.user = "courier" | .contexts[0].context.namespace = "mailroom"
' new.kubeconfig
mv new.kubeconfig courier.kubeconfig
