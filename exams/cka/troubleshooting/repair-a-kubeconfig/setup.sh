kubectl create configmap parcels --from-literal=today=12
kubectl create serviceaccount courier
kubectl create role courier --verb=get,list --resource=configmaps
kubectl create rolebinding courier --role=courier --serviceaccount=mailroom:courier

cd /opt/course/mailroom || exit
file=courier.kubeconfig
server=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
cp /etc/kubernetes/pki/etcd/ca.crt /tmp/other-ca.crt # not the authority of the API server
kubectl --kubeconfig=$file config set-cluster mailroom --server="${server%:*}:6334" \
  --certificate-authority=/tmp/other-ca.crt --embed-certs
kubectl --kubeconfig=$file config set-credentials courier --token="$(kubectl create token courier --duration=48h)"
kubectl --kubeconfig=$file config set-context mailroom --cluster=mailroom --user=currier --namespace=mailroom
kubectl --kubeconfig=$file config use-context mailroom
rm /tmp/other-ca.crt
chown candidate:candidate $file
