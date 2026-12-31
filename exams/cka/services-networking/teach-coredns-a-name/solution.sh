# In the exam: kubectl -n kube-system edit configmap coredns
kubectl -n kube-system get configmap coredns -o yaml > coredns.yaml
sed -i 's|^\( *\)ready$|&\n\1hosts {\n\1    10.20.30.40 db.aquarium.internal\n\1    fallthrough\n\1}|' coredns.yaml
grep -A 4 hosts coredns.yaml
kubectl apply --server-side --force-conflicts -f coredns.yaml
# CoreDNS finds the change by itself after a minute or two. New Pods have it at once
kubectl -n kube-system rollout restart deployment coredns
kubectl -n kube-system rollout status deployment coredns --timeout=60s
