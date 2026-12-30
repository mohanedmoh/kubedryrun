# activeDeadlineSeconds exists in both places. Here it limits every single Pod, and the Job could go on for ever.
kubectl apply -f - <<'YAML'
apiVersion: batch/v1
kind: Job
metadata:
  name: posters
  namespace: printshop
spec:
  completions: 6
  parallelism: 3
  backoffLimit: 2
  template:
    spec:
      activeDeadlineSeconds: 90
      restartPolicy: Never
      containers:
      - name: poster
        image: busybox:1.37
        command:
        - sh
        - -c
        - echo "one poster from $HOSTNAME"
YAML
kubectl -n printshop create job stamps-now --from=cronjob/stamps
kubectl -n printshop wait job/posters job/stamps-now --for=condition=Complete --timeout=60s
