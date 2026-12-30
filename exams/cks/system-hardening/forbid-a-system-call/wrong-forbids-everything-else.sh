# The default forbids all calls, and the list allows only these two. The container cannot even start.
sudo mkdir -p /var/lib/kubelet/seccomp/armoury
sudo tee /var/lib/kubelet/seccomp/armoury/no-folders.json <<'JSON'
{"defaultAction": "SCMP_ACT_ERRNO", "syscalls": [{"names": ["mkdir", "mkdirat"], "action": "SCMP_ACT_ALLOW"}]}
JSON
kubectl -n armoury delete pod packer
yq '.spec.securityContext.seccompProfile = {
  "type": "Localhost", "localhostProfile": "armoury/no-folders.json"}' /opt/course/armoury/packer.yaml | kubectl apply -f -
