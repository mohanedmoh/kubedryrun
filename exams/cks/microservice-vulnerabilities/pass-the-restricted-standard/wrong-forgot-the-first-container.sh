# The init container breaks the standard too. No new Pod is accepted, and the old one stays.
kubectl label namespace mint pod-security.kubernetes.io/enforce=restricted
kubectl -n mint patch deployment press --patch='
spec:
  template:
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: web
        securityContext:
          privileged: false
          allowPrivilegeEscalation: false
          capabilities:
            drop: [ALL]
'
