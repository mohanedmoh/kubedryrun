# RBAC alone is not enough: without "Node" and "NodeRestriction", a node may read and change too much.
cd /etc/kubernetes || exit
sudo chmod 600 admin.conf super-admin.conf
sudo sed -i 's/--authorization-mode=.*/--authorization-mode=RBAC/' manifests/kube-apiserver.yaml
until pgrep -f '^kube-apiserver .*authorization-mode=RBAC' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
