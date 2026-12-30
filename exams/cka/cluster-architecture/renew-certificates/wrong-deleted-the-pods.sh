# These Pods only mirror what the kubelet runs from its files. Deleting them restarts nothing.
sudo openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate | tee /opt/course/clockwork/ends.txt
sudo kubeadm certs renew all
kubectl -n kube-system delete pod -l tier=control-plane
kubectl get --raw=/readyz
