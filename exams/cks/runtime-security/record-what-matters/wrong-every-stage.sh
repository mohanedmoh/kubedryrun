# Each request is in the log twice: when it arrives, and when it has its answer.
sudo mkdir -p /etc/kubernetes/audit /var/log/kubernetes/audit
sudo tee /etc/kubernetes/audit/policy.yaml > /dev/null <<'YAML'
apiVersion: audit.k8s.io/v1
kind: Policy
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
    "--audit-log-path=/var/log/kubernetes/audit/audit.log",
    "--audit-log-maxage=7", "--audit-log-maxbackup=2", "--audit-log-maxsize=50"] |
  .spec.containers[0].volumeMounts += [
    {"name": "audit", "mountPath": "/etc/kubernetes/audit", "readOnly": true},
    {"name": "audit-log", "mountPath": "/var/log/kubernetes/audit"}] |
  .spec.volumes += [
    {"name": "audit", "hostPath": {"path": "/etc/kubernetes/audit"}},
    {"name": "audit-log", "hostPath": {"path": "/var/log/kubernetes/audit"}}]' /etc/kubernetes/manifests/kube-apiserver.yaml
until kubectl get --raw=/readyz && kubectl get secrets && sudo test -s /var/log/kubernetes/audit/audit.log; do sleep 1; done
