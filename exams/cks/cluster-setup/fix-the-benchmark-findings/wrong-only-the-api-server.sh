# The API server is right, but etcd still wants no certificate, and two more findings are left.
cd /etc/kubernetes || exit
sudo yq -i '.spec.containers[0].command |= (map(select(test("^--authorization-mode=") | not)) +
  ["--authorization-mode=Node,RBAC", "--enable-admission-plugins=NodeRestriction"])' manifests/kube-apiserver.yaml
until pgrep -f '^kube-apiserver .*authorization-mode=Node,RBAC' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
