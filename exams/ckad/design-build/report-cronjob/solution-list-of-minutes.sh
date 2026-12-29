kubectl -n accounting create cronjob sales-report --image=busybox:1.37 \
  --schedule="0,15,30,45 * * * *" --dry-run=client -o yaml -- cat /reports/today.txt > cronjob.yaml

yq -i '
  .spec.concurrencyPolicy = "Forbid" |
  .spec.successfulJobsHistoryLimit = 2 |
  .spec.failedJobsHistoryLimit = 4 |
  .spec.jobTemplate.spec.activeDeadlineSeconds = 30 |
  .spec.jobTemplate.spec.template.spec.containers[0].volumeMounts = [{"name": "reports", "mountPath": "/reports"}] |
  .spec.jobTemplate.spec.template.spec.volumes = [{"name": "reports", "configMap": {"name": "sales"}}]
' cronjob.yaml

kubectl apply -f cronjob.yaml
