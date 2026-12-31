monkeys_are_apart() {
  ready deployment/monkeys
  prints 'Starting gVisor' kubectl exec deployment/monkeys -- dmesg
}
keeper_stays() {
  monkeys_are_apart
  ready deployment/keeper
  prints "^$(uname -r)\$" kubectl exec deployment/keeper -- uname -r
  # What containerd had before
  prints '^default_runtime_name = .runc.$' ssh worker "sudo grep -o 'default_runtime_name = .*' /etc/containerd/config.toml"
  prints '^2$' ssh worker "sudo grep -c 'runtime_type = \"io.containerd.runc.v2\"' /etc/containerd/config.toml"
  kubectl wait node --all --for=condition=Ready --timeout=2s
}

check 1 "The RuntimeClass gvisor stands for the new runtime" field runtimeclass/gvisor '{.handler}' runsc
WITHIN=30 check 4 "The Pod of monkeys has the kernel of gVisor" monkeys_are_apart
check 2 "The Pod of keeper and the settings are as before" keeper_stays
