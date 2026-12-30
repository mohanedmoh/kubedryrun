# Three Pods are enough here, and six may run at the same time.
kubectl apply -f - <<'YAML'
apiVersion: batch/v1
kind: Job
metadata:
  name: posters
  namespace: printshop
spec:
  completions: 3
  parallelism: 6
  backoffLimit: 2
  activeDeadlineSeconds: 90
  template:
    spec:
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
