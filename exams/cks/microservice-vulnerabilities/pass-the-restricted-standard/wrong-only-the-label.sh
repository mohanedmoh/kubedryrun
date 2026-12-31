# The old Pod still runs, but the next one would be refused.
kubectl label namespace mint pod-security.kubernetes.io/enforce=restricted
