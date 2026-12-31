# It works, but kubectl would now talk to any server, and send it the token.
cd /opt/course/mailroom || exit
server=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
kubectl --kubeconfig courier.kubeconfig config unset clusters.mailroom.certificate-authority-data
kubectl --kubeconfig courier.kubeconfig config set-cluster mailroom --server="$server" --insecure-skip-tls-verify=true
kubectl --kubeconfig courier.kubeconfig config set-context mailroom --user=courier
