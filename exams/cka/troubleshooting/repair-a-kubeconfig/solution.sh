cd /opt/course/mailroom || exit
export KUBECONFIG=courier.kubeconfig
mine=/home/candidate/.kube/config

# The context wants a user "currier", but the file only has "courier"
kubectl config set-context mailroom --user=courier

# "connection refused": the API server listens on another port, which your own file knows
kubectl config set-cluster mailroom --server="$(yq '.clusters[0].cluster.server' $mine)"

# "certificate signed by unknown authority": the file trusts another one
yq '.clusters[0].cluster.certificate-authority-data | @base64d' $mine > ca.crt
kubectl config set-cluster mailroom --certificate-authority=ca.crt --embed-certs

kubectl get configmaps
