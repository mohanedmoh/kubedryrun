# The new files are there, but the API server has read the old ones.
sudo openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate | tee /opt/course/clockwork/ends.txt
sudo kubeadm certs renew all
