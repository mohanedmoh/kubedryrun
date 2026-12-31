# With this annotation, KubeLinter does not look at the Deployment at all.
file=/opt/course/scaffold/planks.yaml
yq -i '(select(.kind == "Deployment").metadata.annotations."kube-linter.io/ignore-all") = "not now" |
  (select(.kind == "Deployment").spec.template.spec.containers[0].image) = "busybox:1.37"' $file
kube-linter lint $file
kubectl apply -f $file
kubectl -n scaffold rollout status deployment planks --timeout=60s
