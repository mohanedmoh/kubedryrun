# No new Pod comes, but the old ones stay.
kubectl cordon "$(kubectl get node -o name | grep worker)"
kubectl -n ballroom get pod guest -o yaml > /opt/course/ballroom/guest.yaml
kubectl -n ballroom delete pod guest
