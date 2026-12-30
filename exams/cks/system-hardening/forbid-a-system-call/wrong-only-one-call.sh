# Many programs use the other call. On ARM machines there is only "mkdirat".
sudo mkdir -p /var/lib/kubelet/seccomp/armoury
sudo tee /var/lib/kubelet/seccomp/armoury/no-folders.json <<'JSON'
{"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["mkdir"], "action": "SCMP_ACT_ERRNO"}]}
JSON
kubectl -n armoury delete pod packer
yq '.spec.securityContext.seccompProfile = {
  "type": "Localhost", "localhostProfile": "armoury/no-folders.json"}' /opt/course/armoury/packer.yaml | kubectl apply -f -
kubectl -n armoury wait pod packer --for=condition=Ready --timeout=60s
