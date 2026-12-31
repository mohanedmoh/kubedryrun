# The command works, but as the administrator.
kubectl config view --raw --minify --flatten > /opt/course/mailroom/courier.kubeconfig
kubectl --kubeconfig /opt/course/mailroom/courier.kubeconfig config set-context --current --namespace=mailroom
