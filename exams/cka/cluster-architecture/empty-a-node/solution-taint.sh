# This taint keeps new Pods away and sends off those that are there. Only the Pods of DaemonSets tolerate it
kubectl -n ballroom get pod guest -o yaml > /opt/course/ballroom/guest.yaml
kubectl taint node "$(kubectl get node -o name | grep worker | cut -d / -f 2)" new-memory=soon:NoExecute
kubectl -n ballroom rollout status deployment dancers --timeout=60s
