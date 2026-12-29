kubectl -n library patch deployment catalogue --patch '
spec:
  template:
    spec:
      initContainers:
      - name: wait-for-db
        image: busybox:1.37
        command: [sh, -c, "until nc -z -w 1 books-db 6379; do sleep 1; done"]
'
kubectl -n library scale deployment books-db --replicas=1
kubectl -n library rollout status deployment catalogue --timeout=60s
