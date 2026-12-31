limits() {
  field cronjob/sales-report '{.spec.successfulJobsHistoryLimit}' 2
  field cronjob/sales-report '{.spec.failedJobsHistoryLimit}' 4
  field cronjob/sales-report '{.spec.jobTemplate.spec.activeDeadlineSeconds}' 30
}
# Starts a run now, instead of waiting for the schedule. If it is not finished in time, the next try goes on waiting for it
kubectl delete job try-now --ignore-not-found
prints_the_report() {
  kubectl get job try-now || kubectl create job try-now --from=cronjob/sales-report # lint: not in the question
  kubectl wait job/try-now --for=condition=Complete --timeout=8s
  prints 'Sales report: 37 paintings' kubectl logs job/try-now
}

check 1 "It runs every 15 minutes" prints '^((\*|0|0-59)/15|0,15,30,45) \* \* \* \*$' kubectl get cronjob sales-report -o jsonpath='{.spec.schedule}'
check 1 "Runs never overlap" field cronjob/sales-report '{.spec.concurrencyPolicy}' Forbid # lint: not in the question
check 2 "The limits for old Jobs and for the time are set" limits
WITHIN=30 check 2 "A run prints the report" prints_the_report
