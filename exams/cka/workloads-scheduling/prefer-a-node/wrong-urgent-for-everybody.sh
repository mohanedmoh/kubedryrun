# A global default gives this priority to every new Pod in the cluster that names no class.
kubectl create priorityclass newsroom-urgent --value=1000 --global-default=true
kubectl -n newsroom patch deployment press --patch '
spec:
  template:
    spec:
      priorityClassName: newsroom-urgent
      nodeSelector: null
      affinity:
        nodeAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 1
            preference:
              matchExpressions:
              - {key: disk, operator: In, values: [ssd]}
'
kubectl -n newsroom rollout status deployment press --timeout=60s
