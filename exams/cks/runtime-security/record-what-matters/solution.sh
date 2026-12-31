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
- level: None
YAML

# The API server runs in a Pod, so it only sees both folders if they are mounted. By hand, "sudo vim" does the same
manifest=/etc/kubernetes/manifests/kube-apiserver.yaml
sudo cp $manifest /root
sudo yq -i '
  .spec.containers[0].command += [
    "--audit-policy-file=/etc/kubernetes/audit/policy.yaml",
    "--audit-log-path=/var/log/kubernetes/audit/audit.log",
    "--audit-log-maxage=7", "--audit-log-maxbackup=2", "--audit-log-maxsize=50"] |
  .spec.containers[0].volumeMounts += [
    {"name": "audit", "mountPath": "/etc/kubernetes/audit", "readOnly": true},
    {"name": "audit-log", "mountPath": "/var/log/kubernetes/audit"}] |
  .spec.volumes += [
    {"name": "audit", "hostPath": {"path": "/etc/kubernetes/audit", "type": "Directory"}},
    {"name": "audit-log", "hostPath": {"path": "/var/log/kubernetes/audit", "type": "Directory"}}]' $manifest

# The kubelet starts it again. Now every read of a Secret is in the log
until kubectl get --raw=/readyz && kubectl get secrets && sudo grep -q '"resource":"secrets"' /var/log/kubernetes/audit/audit.log; do sleep 1; done
