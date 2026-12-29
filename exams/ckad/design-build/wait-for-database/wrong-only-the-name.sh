# The name of the Service exists before the database does, so this waits for nothing.
kubectl -n library patch deployment catalogue --patch '
spec:
  template:
    spec:
      initContainers:
      - name: wait-for-db
        image: busybox:1.37
        command: [sh, -c, "until nslookup books-db.library.svc.cluster.local; do sleep 1; done"]
'
# The new Pod has crashed before anybody switches the database on
until kubectl -n library get pod -l app=catalogue -o json |
  jq -e '.items[].status | select(.initContainerStatuses and .containerStatuses[0].restartCount > 0)'; do sleep 1; done
kubectl -n library scale deployment books-db --replicas=1
kubectl -n library rollout status deployment catalogue --timeout=60s
