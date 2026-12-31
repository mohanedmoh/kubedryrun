# The API server lists what is wrong with the Pods that are already there. They go on running
kubectl label namespace mint pod-security.kubernetes.io/enforce=restricted

# What counts for all containers can stand at the Pod. The rest is needed for each of them, also for the first one
kubectl -n mint patch deployment press --patch='
spec:
  template:
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      initContainers:
      - name: prepare
        securityContext:
          allowPrivilegeEscalation: false
          capabilities:
            drop: [ALL]
      containers:
      - name: web
        securityContext:
          privileged: false
          allowPrivilegeEscalation: false
          capabilities:
            drop: [ALL]
'
kubectl -n mint rollout status deployment press --timeout=60s
