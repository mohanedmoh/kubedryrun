# "required" is another way to write the nodeSelector.
kubectl create priorityclass newsroom-urgent --value=1000
kubectl -n newsroom patch deployment press --patch '
spec:
  template:
    spec:
      priorityClassName: newsroom-urgent
      nodeSelector: null
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - {key: disk, operator: In, values: [ssd]}
'
