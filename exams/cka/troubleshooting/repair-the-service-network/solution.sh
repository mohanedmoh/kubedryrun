# kube-proxy turns Services into rules on every node. The old rules still work, but there are no new ones
kubectl -n kube-system get pod -o wide
kubectl -n kube-system logs --selector k8s-app=kube-proxy --tail 3
echo kube-proxy > /opt/course/refinery/component.txt

# mode: iptable is none of the modes that exist. In the exam, kubectl edit does the same
kubectl -n kube-system get configmap kube-proxy -o yaml | sed 's/mode: iptable$/mode: iptables/' | kubectl replace -f -

# It reads the file when it starts
kubectl -n kube-system rollout restart daemonset kube-proxy
kubectl -n kube-system rollout status daemonset kube-proxy --timeout=90s
