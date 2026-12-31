inside() { kubectl exec deployment/agent -- "$@"; }
answers() {
  ready deployment/agent
  prints 'all quiet' kubectl exec deployment/desk -- wget -qO- -T2 http://agent:9376
}
# A container that shares one of these with its machine has the same number as the first process there
shares_nothing() {
  local kind
  answers
  for kind in net pid ipc; do
    [[ $(inside readlink "/proc/self/ns/$kind") != "$(readlink "/proc/1/ns/$kind")" ]] ||
      { echo "The agent still shares this with its machine: $kind"; return 1; }
  done
}
has_no_folder() {
  answers
  field deployment/agent '{.spec.template.spec.volumes[*].hostPath.path}' ''
  must_fail kubectl exec deployment/agent -- ls /machine/kubernetes
}
has_no_rights() {
  answers
  prints 'CapBnd:\s0000000000000000' inside grep CapBnd /proc/1/status
  prints 'NoNewPrivs:\s1' inside grep NoNewPrivs /proc/1/status
}

check 3 "The agent answers, and shares nothing with its machine" shares_nothing
check 2 "The agent answers, and has no folder of its machine" has_no_folder
check 2 "The agent answers, without capabilities and without a way to more rights" has_no_rights
