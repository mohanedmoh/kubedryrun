kubeadm config print init-defaults |
  yq '(select(.kind == "ClusterConfiguration") | .controlPlaneEndpoint) = "api.summit.example" |
    (select(.kind == "ClusterConfiguration") | .networking) = {"podSubnet": "10.50.0.0/16", "serviceSubnet": "10.60.0.0/16"}' \
  > /opt/course/summit/kubeadm.yaml
kubeadm config images list --config /opt/course/summit/kubeadm.yaml > /opt/course/summit/images.txt
echo "sudo kubeadm init --upload-certs --config=kubeadm.yaml" > /opt/course/summit/first.sh
