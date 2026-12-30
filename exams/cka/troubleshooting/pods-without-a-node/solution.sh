kubectl -n kube-system get pod
kubectl -n kube-system logs --selector component=kube-scheduler --tail 3
echo kube-scheduler > /opt/course/carousel/component.txt

sudo ls /etc/kubernetes
sudo sed -i 's|/etc/kubernetes/scheduler.config|/etc/kubernetes/scheduler.conf|' /etc/kubernetes/manifests/kube-scheduler.yaml
