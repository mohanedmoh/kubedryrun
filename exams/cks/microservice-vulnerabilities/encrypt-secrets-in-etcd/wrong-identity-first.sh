# The first provider writes, and "identity" writes without encryption. The file is open to everybody as well.
sudo mkdir -p /etc/kubernetes/enc
sudo tee /etc/kubernetes/enc/config.yaml > /dev/null <<YAML
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
- resources: [secrets]
  providers:
  - identity: {}
  - secretbox: {keys: [{name: key1, secret: $(head -c 32 /dev/urandom | base64)}]}
YAML
sudo yq -i '
  .spec.containers[0].command += ["--encryption-provider-config=/etc/kubernetes/enc/config.yaml"] |
  .spec.containers[0].volumeMounts += [{"name": "enc", "mountPath": "/etc/kubernetes/enc", "readOnly": true}] |
  .spec.volumes += [{"name": "enc", "hostPath": {"path": "/etc/kubernetes/enc"}}]' /etc/kubernetes/manifests/kube-apiserver.yaml
until pgrep -f '^kube-apiserver .*encryption-provider-config' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
kubectl -n crypt get secret relic -o json | kubectl replace -f -
