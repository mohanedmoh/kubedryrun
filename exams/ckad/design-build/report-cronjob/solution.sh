kubectl apply -f - <<'YAML'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: sales-report
  namespace: accounting
spec:
  schedule: "*/15 * * * *"
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 2
  failedJobsHistoryLimit: 4
  jobTemplate:
    spec:
      activeDeadlineSeconds: 30
      template:
        spec:
          restartPolicy: Never
          containers:
          - name: report
            image: busybox:1.37
            command: [cat, /reports/today.txt]
            volumeMounts:
            - name: reports
              mountPath: /reports
          volumes:
          - name: reports
            configMap:
              name: sales
YAML
