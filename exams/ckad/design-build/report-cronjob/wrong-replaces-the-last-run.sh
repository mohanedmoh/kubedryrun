# "Replace" stops the run that is still going. The question asks not to start a new one.
# The time limit is also in the wrong place: on the Pod instead of the Job.
kubectl apply -f - <<'YAML'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: sales-report
  namespace: accounting
spec:
  schedule: "*/15 * * * *"
  concurrencyPolicy: Replace
  successfulJobsHistoryLimit: 2
  failedJobsHistoryLimit: 4
  jobTemplate:
    spec:
      template:
        spec:
          activeDeadlineSeconds: 30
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
