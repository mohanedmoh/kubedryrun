# Starts from the kubeconfig of the administrator, and a ClusterRole that counts in one namespace only
cd /opt/course/embassy || exit
request=$(base64 -w0 noor.csr) yq -n '
  .apiVersion = "certificates.k8s.io/v1" | .kind = "CertificateSigningRequest" | .metadata.name = "embassy-noor" |
  .spec = {"request": strenv(request), "signerName": "kubernetes.io/kube-apiserver-client", "usages": ["client auth"]}
' | kubectl create -f -
kubectl certificate approve embassy-noor
until kubectl get csr embassy-noor -o jsonpath='{.status.certificate}' | grep .; do sleep 1; done
kubectl get csr embassy-noor -o yaml | yq '.status.certificate | @base64d' > noor.crt

kubectl create clusterrole embassy-deployer --verb=get,list,create --resource=deployments.apps
kubectl -n embassy create rolebinding noor --clusterrole=embassy-deployer --user=noor

kubectl config view --raw --minify --flatten > noor.kubeconfig
crt=$(base64 -w0 noor.crt) key=$(base64 -w0 noor.key) yq -i '
  .users = [{"name": "noor", "user": {"client-certificate-data": strenv(crt), "client-key-data": strenv(key)}}] |
  .contexts[0].context.user = "noor" | .contexts[0].context.namespace = "embassy"
' noor.kubeconfig
