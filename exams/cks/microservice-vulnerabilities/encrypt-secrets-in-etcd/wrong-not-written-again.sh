# Everything is ready for new Secrets, but the old one is still in etcd as it was.
sudo mkdir -p /etc/kubernetes/enc
sudo tee /etc/kubernetes/enc/config.yaml > /dev/null <<YAML
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
- resources: [secrets]
  providers:
  - secretbox: {keys: [{name: key1, secret: $(head -c 32 /dev/urandom | base64)}]}
  - identity: {}
YAML
sudo chmod 600 /etc/kubernetes/enc/config.yaml
sudo yq -i '
  .spec.containers[0].command += ["--encryption-provider-config=/etc/kubernetes/enc/config.yaml"] |
  .spec.containers[0].volumeMounts += [{"name": "enc", "mountPath": "/etc/kubernetes/enc", "readOnly": true}] |
  .spec.volumes += [{"name": "enc", "hostPath": {"path": "/etc/kubernetes/enc"}}]' /etc/kubernetes/manifests/kube-apiserver.yaml
until pgrep -f '^kube-apiserver .*encryption-provider-config' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
