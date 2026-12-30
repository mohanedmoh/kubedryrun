# The API shows such a Pod with the name of its node at the end
beacon() {
  local node
  node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
  echo "pod/beacon-$node"
}
started_by_the_kubelet() {
  local pod
  pod=$(beacon)
  field "$pod" '{.metadata.annotations.kubernetes\.io/config\.source}' file # lint: not in the question
  field "$pod" '{.spec.containers[*].image}' nginx:1.29-alpine
  ready "$pod"
  prints '^staticPodPath: /etc/kubelet.d$' ssh worker sudo grep staticPodPath /var/lib/kubelet/config.yaml
}
has_a_probe() {
  kubectl get "$(beacon)" -o json | jq -e '.spec.containers[0] | .livenessProbe.httpGet as $get |
    $get.path == "/" and ($get.port == 80 or any(.ports[]?; .name == $get.port and .containerPort == 80))' ||
    { echo "The container has no liveness probe for the path / on port 80"; return 1; }
}

WITHIN=60 check 4 "The kubelet of worker runs the Pod beacon by itself" started_by_the_kubelet
check 2 "A liveness probe opens / on port 80" has_a_probe
