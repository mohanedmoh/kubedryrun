begin=$(date -u +%FT%TZ)
machine() {
  kubectl create -f - <<YAML
apiVersion: v1
kind: Pod
metadata:
  name: $1
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: machine
    image: busybox:1.37
    command: [sh, -c, "$2"]
    resources:
      requests: {cpu: 10m, memory: 8Mi}
      limits: {cpu: $3, memory: $4}
YAML
}
machine press "exec sleep infinity" 500m 256Mi
machine drill "while :; do :; done" 150m 64Mi
machine saw "head -c 60000000 /dev/zero > /dev/shm/wood; exec sleep infinity" 100m 128Mi
machine paint "while :; do sleep 0.1; done" 100m 64Mi
# The first numbers arrive after about half a minute. Older ones belong to Pods from before a reset.
fresh() {
  kubectl get pods.metrics.k8s.io -o jsonpath='{range .items[*]}{.timestamp}{"\n"}{end}' | awk -v begin="$begin" '$1 >= begin' | wc -l
}
until [ "$(fresh)" = 4 ]; do sleep 1; done
until kubectl top pod drill --no-headers | awk '{ exit $2 + 0 < 80 }'; do sleep 1; done
until kubectl top pod saw --no-headers | awk '{ exit $3 + 0 < 40 }'; do sleep 1; done
