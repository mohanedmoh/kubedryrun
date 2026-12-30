# Does the inspector answer?
curl -s --cacert /etc/kubernetes/turnstile/ca.crt https://10.96.77.77/review \
  --data '{"kind": "ImageReview", "spec": {"containers": [{"image": "busybox"}]}}'

cat <<'YAML' | sudo tee /etc/kubernetes/turnstile/inspector.kubeconfig
apiVersion: v1
kind: Config
clusters:
- name: inspector
  cluster:
    server: https://10.96.77.77/review
    certificate-authority: /etc/kubernetes/turnstile/ca.crt
contexts:
- name: inspector
  context:
    cluster: inspector
    user: api-server
current-context: inspector
users:
- name: api-server
  user: {}
YAML

cat <<'YAML' | sudo tee /etc/kubernetes/turnstile/admission.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImagePolicyWebhook
  configuration:
    imagePolicy:
      kubeConfigFile: /etc/kubernetes/turnstile/inspector.kubeconfig
      allowTTL: 50
      denyTTL: 50
      retryBackoff: 500
      defaultAllow: false
YAML

manifest=/etc/kubernetes/manifests/kube-apiserver.yaml
sudo cp $manifest /root
sudo yq -i '
  .spec.containers[0].command |= (map(sub("^(--enable-admission-plugins=.*)$", "${1},ImagePolicyWebhook")) +
    ["--admission-control-config-file=/etc/kubernetes/turnstile/admission.yaml"]) |
  .spec.containers[0].volumeMounts += [{"name": "turnstile", "mountPath": "/etc/kubernetes/turnstile", "readOnly": true}] |
  .spec.volumes += [{"name": "turnstile", "hostPath": {"path": "/etc/kubernetes/turnstile", "type": "Directory"}}]' $manifest
until pgrep -f '^kube-apiserver .*ImagePolicyWebhook' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
