# The kubelet also works if the certificate is where its configuration looks for it
ssh worker sudo cp /etc/kubernetes/pki/ca.crt /etc/kubernetes/pki/cluster-ca.crt
ssh worker sudo systemctl enable kubelet
kubectl wait node --all --for=condition=Ready --timeout=60s
