sudo openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate | tee /opt/course/clockwork/ends.txt
sudo kubeadm certs renew all

# A program reads its certificate when it starts. The kubelet starts these containers again
sudo crictl ps --quiet --name 'kube-apiserver|kube-controller-manager|kube-scheduler|etcd' | xargs sudo crictl --timeout 30s stop
sleep_until_ready() { until kubectl get --raw=/readyz; do sleep 1; done; }
sleep_until_ready
