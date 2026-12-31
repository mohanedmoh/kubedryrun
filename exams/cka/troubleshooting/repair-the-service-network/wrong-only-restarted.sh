# The new Pods read the same mistake.
echo kube-proxy > /opt/course/refinery/component.txt
kubectl -n kube-system rollout restart daemonset kube-proxy
