cd /etc/kubernetes || exit
sudo cp -r manifests /root/manifests

# 1.1.13
sudo chmod 600 admin.conf super-admin.conf
# 2.2
sudo sed -i 's/--client-cert-auth=false/--client-cert-auth=true/' manifests/etcd.yaml
# 1.2.6, 1.2.7, 1.2.8 and 1.2.14
sudo yq -i '.spec.containers[0].command |= (map(select(test("^--authorization-mode=") | not)) +
  ["--authorization-mode=Node,RBAC", "--enable-admission-plugins=NodeRestriction"])' manifests/kube-apiserver.yaml
# 1.3.2
sudo yq -i '.spec.containers[0].command += ["--profiling=false"]' manifests/kube-controller-manager.yaml

# kube-bench looks at the processes, so it needs the new ones
checks=1.1.13,1.2.6,1.2.7,1.2.8,1.2.14,1.3.2,2.2
until [ "$(sudo kube-bench run --benchmark cis-2.0 --targets master,etcd --check $checks 2> /dev/null | grep -c '^\[PASS\]')" = 7 ] &&
  kubectl get --raw=/readyz; do sleep 2; done
kubectl -n kube-system wait pod --selector=tier=control-plane --for=condition=Ready --timeout=120s
