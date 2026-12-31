# A typing mistake in the manifest, and nobody looked whether the API server came back.
cd /etc/kubernetes || exit
sudo chmod 600 admin.conf super-admin.conf
sudo sed -i 's/--client-cert-auth=false/--client-cert-auth=true/' manifests/etcd.yaml
sudo sed -i 's/--authorization-mode=.*/--authorization-mode=Node,Rbac/' manifests/kube-apiserver.yaml
while pgrep -f '^kube-apiserver .*AlwaysAllow' > /dev/null; do sleep 1; done
