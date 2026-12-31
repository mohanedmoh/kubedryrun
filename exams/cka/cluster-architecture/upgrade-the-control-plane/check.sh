control_plane_is_new() {
  local part
  for part in kube-apiserver kube-controller-manager kube-scheduler; do
    prints ':v1.37.4$' kubectl -n kube-system get pod -l "component=$part" -o jsonpath='{.items[*].spec.containers[*].image}'
    kubectl -n kube-system wait pod -l "component=$part" --for=condition=Ready --timeout=2s
  done
  # kubeadm writes it down when an upgrade has worked
  prints '^kubernetesVersion: v1.37.4$' kubectl -n kube-system get configmap kubeadm-config -o jsonpath='{.data.ClusterConfiguration}'
}
node_is_new() {
  local node
  node=$(kubectl get node -l node-role.kubernetes.io/control-plane -o name)
  field "$node" '{.status.nodeInfo.kubeletVersion}' v1.37.4
  kubectl wait "$node" --for=condition=Ready --timeout=2s
  [[ -z $(kubectl get "$node" -o jsonpath='{.spec.unschedulable}') ]] || { echo "the node accepts no Pods"; return 1; }
  prints '^v1.37.0$' kubectl get node -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[*].status.nodeInfo.kubeletVersion}'
}

WITHIN=60 check 4 "The control plane runs v1.37.4" control_plane_is_new
WITHIN=60 check 3 "The kubelet of this node has the new version, and the node accepts Pods" node_is_new
check 1 "kubectl has the new version" prints '^Client Version: v1.37.4$' kubectl version --client
