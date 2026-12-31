# Another block of the Corefile, only for names that end with aquarium.internal
kubectl -n kube-system get configmap coredns -o yaml |
  yq '.data.Corefile += "aquarium.internal:53 {\n    hosts {\n        10.20.30.40 db.aquarium.internal\n    }\n}\n"' > coredns.yaml
kubectl apply --server-side --force-conflicts -f coredns.yaml
# CoreDNS finds the change by itself after a minute or two. New Pods have it at once
kubectl -n kube-system rollout restart deployment coredns
kubectl -n kube-system rollout status deployment coredns --timeout=60s
