# The API server cannot see the policy in its container, and does not start any more.
sudo mkdir -p /etc/kubernetes/audit /var/log/kubernetes/audit
sudo tee /etc/kubernetes/audit/policy.yaml > /dev/null <<'YAML'
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages: [RequestReceived]
rules:
- level: Metadata
  resources:
  - group: ""
    resources: [secrets, configmaps]
YAML
sudo yq -i '.spec.containers[0].command += [
  "--audit-policy-file=/etc/kubernetes/audit/policy.yaml",
  "--audit-log-path=/var/log/kubernetes/audit/audit.log",
  "--audit-log-maxage=7", "--audit-log-maxbackup=2", "--audit-log-maxsize=50"]' /etc/kubernetes/manifests/kube-apiserver.yaml
while kubectl get --raw=/readyz; do sleep 1; done
