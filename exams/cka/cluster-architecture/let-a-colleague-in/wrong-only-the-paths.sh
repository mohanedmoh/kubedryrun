# Without --embed-certs the file only has the paths, and they do not exist on another computer.
cd /opt/course/embassy || exit
kubectl apply -f - <<YAML
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: embassy-noor
spec:
  request: $(base64 -w0 noor.csr)
  signerName: kubernetes.io/kube-apiserver-client
  usages: [client auth]
YAML
kubectl certificate approve embassy-noor
kubectl wait csr embassy-noor --for=jsonpath='{.status.certificate}' --timeout=30s
kubectl get csr embassy-noor -o jsonpath='{.status.certificate}' | base64 -d > noor.crt

kubectl -n embassy create role deployer --verb=get,list,create --resource=deployments
kubectl -n embassy create rolebinding noor-deploys --role=deployer --user=noor

export KUBECONFIG=noor.kubeconfig
server=$(kubectl --kubeconfig ~/.kube/config config view --minify -o jsonpath='{.clusters[0].cluster.server}')
kubectl config set-cluster embassy --server="$server" --certificate-authority=/etc/kubernetes/pki/ca.crt
kubectl config set-credentials noor --client-certificate=noor.crt --client-key=noor.key
kubectl config set-context noor --cluster=embassy --user=noor --namespace=embassy
kubectl config use-context noor
kubectl get deployments
