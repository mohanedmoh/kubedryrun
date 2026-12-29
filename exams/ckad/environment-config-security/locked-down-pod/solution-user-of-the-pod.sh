# The user can also be set for the whole Pod. The other settings only exist for containers.
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: keeper
  namespace: vault
spec:
  securityContext:
    runAsUser: 1000
    runAsNonRoot: true
    fsGroup: 1000
  containers:
  - name: keeper
    image: busybox:1.37
    args: [sleep, infinity]
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: [ALL]
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir:
      medium: Memory
YAML
