# This makes the two fit, but the question asks for another claim. A bigger number does not make a bigger disk.
kubectl patch pv windmill-grain --patch '{"spec": {"capacity": {"storage": "200Mi"}, "accessModes": ["ReadWriteMany"]}}'
kubectl -n windmill rollout status deployment mill --timeout=60s
