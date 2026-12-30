# Without an endpoint for all of them, the cluster can never have a second control plane.
cat > /opt/course/summit/kubeadm.yaml <<YAML
apiVersion: kubeadm.k8s.io/v1beta4
kind: ClusterConfiguration
kubernetesVersion: $(kubeadm version --output short)
networking:
  podSubnet: 10.50.0.0/16
  serviceSubnet: 10.60.0.0/16
YAML
kubeadm config images list --config /opt/course/summit/kubeadm.yaml > /opt/course/summit/images.txt
echo "kubeadm init --config /opt/course/summit/kubeadm.yaml --upload-certs" > /opt/course/summit/first.sh
