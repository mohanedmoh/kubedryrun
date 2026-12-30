# 1.3.2 is what kubeadm leaves out. All others are changed here
cd /etc/kubernetes || exit
chmod 644 admin.conf super-admin.conf
sed -i 's/--client-cert-auth=true/--client-cert-auth=false/' manifests/etcd.yaml
sed -i 's/--authorization-mode=.*/--authorization-mode=AlwaysAllow/; /--enable-admission-plugins=/d' manifests/kube-apiserver.yaml
until pgrep -f '^kube-apiserver .*AlwaysAllow' > /dev/null && pgrep -f '^etcd .*client-cert-auth=false' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
