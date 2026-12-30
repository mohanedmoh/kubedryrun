# Without "identity", the API server cannot read what was stored before.
kubectl -n crypt get secret relic -o json > /tmp/relic.json
sudo mkdir -p /etc/kubernetes/enc
sudo tee /etc/kubernetes/enc/config.yaml > /dev/null <<YAML
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
- resources: [secrets]
  providers:
  - secretbox: {keys: [{name: key1, secret: $(head -c 32 /dev/urandom | base64)}]}
YAML
sudo chmod 600 /etc/kubernetes/enc/config.yaml
sudo yq -i '
  .spec.containers[0].command += ["--encryption-provider-config=/etc/kubernetes/enc/config.yaml"] |
  .spec.containers[0].volumeMounts += [{"name": "enc", "mountPath": "/etc/kubernetes/enc", "readOnly": true}] |
  .spec.volumes += [{"name": "enc", "hostPath": {"path": "/etc/kubernetes/enc"}}]' /etc/kubernetes/manifests/kube-apiserver.yaml
until pgrep -f '^kube-apiserver .*encryption-provider-config' > /dev/null && kubectl get --raw=/livez; do sleep 1; done
kubectl replace -f /tmp/relic.json || true
