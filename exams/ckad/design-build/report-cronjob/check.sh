limits() {
  field cronjob/sales-report '{.spec.successfulJobsHistoryLimit}' 2
  field cronjob/sales-report '{.spec.failedJobsHistoryLimit}' 4
  field cronjob/sales-report '{.spec.jobTemplate.spec.activeDeadlineSeconds}' 30
}
prints_the_report() {
  # Starts a run now, instead of waiting for the schedule
  kubectl delete job try-now --ignore-not-found
  kubectl create job try-now --from=cronjob/sales-report
  kubectl wait job/try-now --for=condition=Complete --timeout=8s
  prints 'Sales report: 37 paintings' kubectl logs job/try-now
}

check 1 "It runs every 15 minutes" prints '^((\*|0|0-59)/15|0,15,30,45) \* \* \* \*$' kubectl get cronjob sales-report -o jsonpath='{.spec.schedule}'
check 1 "Runs never overlap" field cronjob/sales-report '{.spec.concurrencyPolicy}' Forbid # lint: not in the question
check 2 "The limits for old Jobs and for the time are set" limits
check 2 "A run prints the report" prints_the_report
