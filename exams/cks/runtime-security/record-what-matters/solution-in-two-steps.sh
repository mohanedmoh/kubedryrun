# The first policy also records the stage RequestReceived. Those lines stay in the log, also when the policy is right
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
manifest=/etc/kubernetes/manifests/kube-apiserver.yaml
sudo yq -i '
  .spec.containers[0].command += [
    "--audit-policy-file=/etc/kubernetes/audit/policy.yaml",
    "--audit-log-path=/var/log/kubernetes/audit/audit.log"] |
  .spec.containers[0].volumeMounts += [
    {"name": "audit", "mountPath": "/etc/kubernetes/audit", "readOnly": true},
    {"name": "audit-log", "mountPath": "/var/log/kubernetes/audit"}] |
  .spec.volumes += [
    {"name": "audit", "hostPath": {"path": "/etc/kubernetes/audit"}},
    {"name": "audit-log", "hostPath": {"path": "/var/log/kubernetes/audit"}}]' $manifest
until kubectl get --raw=/readyz && kubectl get secrets && sudo grep -q '"stage":"RequestReceived"' /var/log/kubernetes/audit/audit.log; do sleep 1; done

# The change of the manifest starts the API server again, and then it also reads the new policy
echo 'omitStages: [RequestReceived]' | sudo tee -a /etc/kubernetes/audit/policy.yaml
sudo yq -i '.spec.containers[0].command += ["--audit-log-maxage=7", "--audit-log-maxbackup=2", "--audit-log-maxsize=50"]' $manifest
until pgrep -f '^kube-apiserver .*--audit-log-maxage=7' > /dev/null && kubectl get --raw=/readyz; do sleep 1; done
