# An init container that fails is started again, so it does not need a loop of its own.
kubectl -n library patch deployment catalogue --patch '
spec:
  template:
    spec:
      initContainers:
      - name: wait-for-db
        image: busybox:1.37
        command: [nc, -z, -w, "2", books-db.library.svc.cluster.local, "6379"]
'
kubectl -n library scale deployment books-db --replicas=1
kubectl -n library rollout status deployment catalogue --timeout=60s
