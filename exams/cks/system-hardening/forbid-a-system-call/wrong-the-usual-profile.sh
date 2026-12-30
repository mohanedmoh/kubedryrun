# The profile of the container runtime forbids some calls, but not these two.
sudo mkdir -p /var/lib/kubelet/seccomp/armoury
sudo tee /var/lib/kubelet/seccomp/armoury/no-folders.json <<'JSON'
{"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["mkdir", "mkdirat"], "action": "SCMP_ACT_ERRNO"}]}
JSON
kubectl -n armoury delete pod packer
yq '.spec.securityContext.seccompProfile.type = "RuntimeDefault"' /opt/course/armoury/packer.yaml | kubectl apply -f -
kubectl -n armoury wait pod packer --for=condition=Ready --timeout=60s
