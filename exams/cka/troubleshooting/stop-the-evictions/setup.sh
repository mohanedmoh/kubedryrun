# The kubelet wants to keep almost all of the memory free
ssh worker sudo bash -s <<'END'
free=$(awk '/^MemTotal/ {print int($2 / 1024) - 60}' /proc/meminfo)
sed -i "s/^evictionHard:.*/&\n  memory.available: ${free}Mi/" /var/lib/kubelet/config.yaml
systemctl restart kubelet
END
node=$(kubectl get node -l '!node-role.kubernetes.io/control-plane' -o name)
until kubectl get "$node" -o jsonpath='{.spec.taints[*].key}' | grep -q memory-pressure; do sleep 0.5; done
until [[ $(kubectl get deployment tomatoes -o jsonpath='{.status.readyReplicas}') == "" ]] &&
  (($(kubectl get pods --field-selector status.phase=Pending -o name | wc -l) == 2)); do sleep 0.5; done
