sudo mkdir -p /etc/kubernetes/enc
sudo tee /etc/kubernetes/enc/config.yaml > /dev/null <<YAML
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
- resources: [secrets]
  providers:
  # The first one encrypts what is stored from now on. "identity" reads what was stored before
  - secretbox:
      keys:
      - name: key1
        secret: $(head -c 32 /dev/urandom | base64)
  - identity: {}
YAML
sudo chmod 600 /etc/kubernetes/enc/config.yaml

manifest=/etc/kubernetes/manifests/kube-apiserver.yaml
sudo cp $manifest /root
sudo yq -i '
  .spec.containers[0].command += ["--encryption-provider-config=/etc/kubernetes/enc/config.yaml"] |
  .spec.containers[0].volumeMounts += [{"name": "enc", "mountPath": "/etc/kubernetes/enc", "readOnly": true}] |
  .spec.volumes += [{"name": "enc", "hostPath": {"path": "/etc/kubernetes/enc", "type": "Directory"}}]' $manifest

# The old API server answers a little longer, so wait for the new one
until pgrep -f '^kube-apiserver .*encryption-provider-config' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done

# A Secret is encrypted when it is written, so write it again
kubectl -n crypt get secret relic -o json | kubectl replace -f -
