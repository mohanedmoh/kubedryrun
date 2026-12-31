# The Pods run, because nobody has to choose a node for them. But every other new Pod still waits.
echo kube-scheduler > /opt/course/carousel/component.txt
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl -n carousel patch deployment horses --patch "{\"spec\": {\"template\": {\"spec\": {\"nodeName\": \"$node\"}}}}"
kubectl -n carousel rollout status deployment horses --timeout=60s
