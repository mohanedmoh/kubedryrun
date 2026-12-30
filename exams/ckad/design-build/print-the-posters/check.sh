posters_are_printed() {
  field job/posters '{.status.succeeded}' 6
  field job/posters '{.spec.parallelism}' 3
  prints '^one poster from posters-' kubectl logs job/posters
}
limits() {
  field job/posters '{.spec.backoffLimit}' 2
  field job/posters '{.spec.activeDeadlineSeconds}' 90
}
stamps_are_printed() {
  field job/stamps-now '{.status.succeeded}' 1
  prints 'stamps for tomorrow' kubectl logs job/stamps-now
}

check 3 "Six Pods have printed a poster, three at the same time" posters_are_printed
check 2 "The limits for failed Pods and for the time are set" limits
check 2 "The CronJob has run now" stamps_are_printed
