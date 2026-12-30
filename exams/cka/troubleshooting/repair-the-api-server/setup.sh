kubectl create configmap timetable --from-literal=first=05:12
sed -i 's|--etcd-servers=https://127.0.0.1:2379|--etcd-servers=https://127.0.0.1:2397|' /etc/kubernetes/manifests/kube-apiserver.yaml
while kubectl get --raw=/readyz >/dev/null 2>&1; do sleep 0.5; done
# The new container needs a moment to find out that it cannot work
until grep -qs 127.0.0.1:2397 /var/log/pods/kube-system_kube-apiserver-*/kube-apiserver/*.log; do sleep 0.5; done
