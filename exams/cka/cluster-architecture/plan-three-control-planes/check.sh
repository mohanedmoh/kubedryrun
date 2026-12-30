setting() { yq "select(.kind == \"ClusterConfiguration\") | $1" /opt/course/summit/kubeadm.yaml; }
configuration_fits() {
  local version
  kubeadm config validate --config /opt/course/summit/kubeadm.yaml
  version=$(kubectl get node -o jsonpath='{.items[0].status.nodeInfo.kubeletVersion}')
  prints '^api.summit.example(:6443)?$' setting .controlPlaneEndpoint
  prints "^v?${version#v}\$" setting .kubernetesVersion
  prints '^10.50.0.0/16$' setting .networking.podSubnet
  prints '^10.60.0.0/16$' setting .networking.serviceSubnet
}
images_fit() {
  diff <(sort /opt/course/summit/images.txt) <(kubeadm config images list --config /opt/course/summit/kubeadm.yaml 2>/dev/null | sort)
}
command_is_right() {
  prints 'kubeadm +init ' cat /opt/course/summit/first.sh
  prints '[-][-]upload-certs' cat /opt/course/summit/first.sh
  prints '[-][-]config[= ][^ ]*kubeadm.yaml' cat /opt/course/summit/first.sh
}

check 4 "The configuration is valid and has the right settings" configuration_fits
check 1 "The images for this configuration" images_fit
check 2 "The command for the first control plane" command_is_right
