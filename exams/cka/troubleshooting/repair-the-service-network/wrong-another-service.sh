# The next new Service has the same problem.
echo coredns > /opt/course/refinery/component.txt
kubectl -n kube-system rollout restart deployment coredns
kubectl -n refinery delete service pumps
kubectl -n refinery expose deployment pumps --port=80
