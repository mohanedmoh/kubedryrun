# The Pods are gone too, but so is the node.
kubectl -n ballroom get pod guest -o yaml > /opt/course/ballroom/guest.yaml
kubectl delete "$(kubectl get node -o name | grep worker)"
