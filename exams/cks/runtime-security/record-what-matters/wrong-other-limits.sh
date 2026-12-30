# The policy is right, but old files are never deleted.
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
- level: RequestResponse
  verbs: [create, delete]
  namespaces: [chancery]
  resources:
  - group: ""
    resources: [pods]
YAML
sudo yq -i '
  .spec.containers[0].command += [
    "--audit-policy-file=/etc/kubernetes/audit/policy.yaml",
    "--audit-log-path=/var/log/kubernetes/audit/audit.log"] |
  .spec.containers[0].volumeMounts += [
    {"name": "audit", "mountPath": "/etc/kubernetes/audit", "readOnly": true},
    {"name": "audit-log", "mountPath": "/var/log/kubernetes/audit"}] |
  .spec.volumes += [
    {"name": "audit", "hostPath": {"path": "/etc/kubernetes/audit"}},
    {"name": "audit-log", "hostPath": {"path": "/var/log/kubernetes/audit"}}]' /etc/kubernetes/manifests/kube-apiserver.yaml
until kubectl get --raw=/readyz && kubectl get secrets && sudo test -s /var/log/kubernetes/audit/audit.log; do sleep 1; done
