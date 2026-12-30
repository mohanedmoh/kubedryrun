# The new files are there, but the controller manager and the scheduler still use what they read when they started.
sudo openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate | tee /opt/course/clockwork/ends.txt
sudo kubeadm certs renew all
