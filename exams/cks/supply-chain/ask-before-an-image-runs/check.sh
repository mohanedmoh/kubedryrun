# "dry-run=server" asks everybody who has a say, but creates nothing
asks_the_inspector() {
  local answer
  if answer=$(kubectl run probe --image="$1" --dry-run=server 2>&1); then echo "A Pod with the image $1 may run"; return 1; fi
  grep -q 'inspector: no version' <<< "$answer" || { echo "$answer"; return 1; }
}
refuses() {
  asks_the_inspector busybox  # lint: broken image
  asks_the_inspector busybox:latest  # lint: broken image
}
accepts_the_rest() {
  refuses
  kubectl run probe --image=busybox:1.37 --dry-run=server
}
closed_without_an_answer() {
  refuses
  prints '^false$' yq '.plugins[] | select(.name == "ImagePolicyWebhook").configuration.imagePolicy.defaultAllow' /etc/kubernetes/turnstile/admission.yaml
}
keeps_the_other_plugins() {
  refuses
  pgrep -f '^kube-apiserver .*--enable-admission-plugins=[^ ]*NodeRestriction' || { echo "NodeRestriction is off"; return 1; }
}

WITHIN=60 check 4 "Images without a version are refused" refuses
check 1 "Images with a version may run" accepts_the_rest
check 2 "Without an answer, nothing may run" closed_without_an_answer
check 1 "The other plugins are still on" keeps_the_other_plugins
