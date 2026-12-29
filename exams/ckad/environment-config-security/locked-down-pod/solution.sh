kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: keeper
  namespace: vault
spec:
  containers:
  - name: keeper
    image: busybox:1.37
    command: [sleep, infinity]
    securityContext:
      runAsUser: 1000
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: [ALL]
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
YAML
