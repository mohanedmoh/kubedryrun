sudo openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate | tee /opt/course/clockwork/ends.txt
sudo kubeadm certs renew apiserver
sudo crictl ps --quiet --name kube-apiserver | xargs sudo crictl --timeout 30s stop
