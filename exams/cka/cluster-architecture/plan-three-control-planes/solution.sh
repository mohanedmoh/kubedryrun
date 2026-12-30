# kubeadm is of the same version as the cluster. "kubeadm config print init-defaults" shows all settings
cat > /opt/course/summit/kubeadm.yaml <<YAML
apiVersion: kubeadm.k8s.io/v1beta4
kind: ClusterConfiguration
kubernetesVersion: $(kubeadm version --output short)
controlPlaneEndpoint: api.summit.example:6443
networking:
  podSubnet: 10.50.0.0/16
  serviceSubnet: 10.60.0.0/16
YAML
kubeadm config validate --config /opt/course/summit/kubeadm.yaml
kubeadm config images list --config /opt/course/summit/kubeadm.yaml > /opt/course/summit/images.txt
echo "kubeadm init --config /opt/course/summit/kubeadm.yaml --upload-certs" > /opt/course/summit/first.sh
