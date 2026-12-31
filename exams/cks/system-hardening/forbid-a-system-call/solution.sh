# The kubelet looks for profiles in this folder
sudo mkdir -p /var/lib/kubelet/seccomp/armoury
sudo tee /var/lib/kubelet/seccomp/armoury/no-folders.json <<'JSON'
{
  "defaultAction": "SCMP_ACT_ALLOW",
  "syscalls": [
    {"names": ["mkdir", "mkdirat"], "action": "SCMP_ACT_ERRNO"}
  ]
}
JSON

# This part of a Pod cannot be changed, so it has to be made again
cat > packer.yaml <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: packer
  namespace: armoury
spec:
  terminationGracePeriodSeconds: 1
  securityContext:
    seccompProfile:
      type: Localhost
      localhostProfile: armoury/no-folders.json
  containers:
  - name: packer
    image: busybox:1.37
    command: [sleep, infinity]
YAML
kubectl replace --force -f packer.yaml
kubectl -n armoury wait pod packer --for=condition=Ready --timeout=60s
