# Without a mode, kube-proxy chooses one itself
echo kube-proxy > /opt/course/refinery/component.txt
kubectl -n kube-system get configmap kube-proxy -o yaml | sed 's/mode: iptable$/mode: ""/' | kubectl replace -f -
kubectl -n kube-system delete pod --selector k8s-app=kube-proxy
