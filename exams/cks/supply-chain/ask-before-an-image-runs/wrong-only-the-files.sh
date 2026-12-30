# Nothing tells the API server to use them.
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
