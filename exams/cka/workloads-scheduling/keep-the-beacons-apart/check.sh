one_runs_one_waits() {
  field deployment/beacon '{.spec.replicas}' 2
  prints '^1$' bash -c "kubectl get pods -l app=beacon -o json | jq '[.items[] | select(any(.status.conditions[]?; .type == \"Ready\" and .status == \"True\"))] | length'"
  prints '^1$' bash -c "kubectl get pods -l app=beacon -o json | jq '[.items[] | select(any(.status.conditions[]?; .type == \"PodScheduled\" and .reason == \"Unschedulable\"))] | length'"
}
rule_is_strict() {
  prints 'kubernetes\.io/hostname' kubectl get deployment beacon -o jsonpath='{.spec.template.spec.affinity.podAntiAffinity.requiredDuringSchedulingIgnoredDuringExecution[*].topologyKey}' # lint: not in the question
}

WITHIN=30 check 4 "One Pod runs and the other one has no node" one_runs_one_waits
check 2 "The rule is about nodes and is not only a wish" rule_is_strict
