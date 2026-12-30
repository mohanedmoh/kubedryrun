# The requests succeed, but the trial is over.
kubectl -n jazzclub scale deployment tickets-trial --replicas=0
