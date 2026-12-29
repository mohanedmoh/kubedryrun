upgraded() {
  prints '"replicas":3' helm -n garden get values seeds -o json
  prints '"greeting":"Seeds for the spring"' helm -n garden get values seeds -o json
  ready deployment/seeds
  field deployment/seeds '{.status.readyReplicas}' 3
}
removed() {
  must_fail helm -n garden status tools
  must_fail kubectl get deployment tools
}

check 4 "The release seeds has 3 replicas and its own greeting" upgraded
check 2 "The release tools is gone" removed
