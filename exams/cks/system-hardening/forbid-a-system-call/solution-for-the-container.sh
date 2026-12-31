sudo install -D -m 644 /dev/stdin /var/lib/kubelet/seccomp/armoury/no-folders.json <<'JSON'
{
  "defaultAction": "SCMP_ACT_ALLOW",
  "syscalls": [
    {"names": ["mkdir"], "action": "SCMP_ACT_ERRNO", "errnoRet": 1},
    {"names": ["mkdirat"], "action": "SCMP_ACT_ERRNO", "errnoRet": 1}
  ]
}
JSON
kubectl -n armoury delete pod packer
yq '.spec.containers[0].securityContext.seccompProfile = {
  "type": "Localhost", "localhostProfile": "armoury/no-folders.json"}' /opt/course/armoury/packer.yaml | kubectl apply -f -
kubectl -n armoury wait pod packer --for=condition=Ready --timeout=60s
