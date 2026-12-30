ssh worker "echo net.ipv4.ip_forward=1 | sudo tee -a /etc/sysctl.d/99-kubernetes.conf; sudo sysctl -w net.ipv4.ip_forward=1"
# The hash of the certificate can also come from the cluster itself, and a file can hold all settings
token=$(sudo kubeadm token create)
hash=$(sudo kubeadm token create --print-join-command | grep -o 'sha256:[0-9a-f]*')
address=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
cat > join.yaml <<YAML
apiVersion: kubeadm.k8s.io/v1beta4
kind: JoinConfiguration
discovery:
  bootstrapToken:
    token: $token
    apiServerEndpoint: ${address#https://}
    caCertHashes: ["$hash"]
nodeRegistration:
  ignorePreflightErrors: [SystemVerification]
  kubeletExtraArgs:
  - name: node-labels
    value: disk=ssd
YAML
ssh worker "cat > join.yaml; sudo kubeadm join --config join.yaml" < join.yaml
