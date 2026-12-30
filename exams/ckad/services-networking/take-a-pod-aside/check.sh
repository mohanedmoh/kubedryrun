# The Pod that answers meow, whatever labels it has now
cat_among_dogs() {
  local pod
  for pod in $(kubectl get pod -o jsonpath='{.items[*].metadata.name}'); do
    if kubectl exec "$pod" -- grep -q meow /www/index.html 2>/dev/null; then echo "$pod"; fi
  done
}
right_name() {
  local cat
  cat=$(cat_among_dogs)
  [[ $cat ]] || { echo "no Pod answers meow any more"; return 1; }
  prints "^(pod/)?$cat$" cat /opt/course/kennel/pod.txt
}
only_dogs() {
  local cat names
  cat=$(cat_among_dogs)
  [[ $cat ]] || { echo "no Pod answers meow any more"; return 1; }
  names=$(kubectl get endpointslices -l kubernetes.io/service-name=dogs -o json |
    jq -r '[.items[].endpoints[]? | select(.conditions.ready) | .targetRef.name] | join(" ")')
  [[ " $names " != *" $cat "* ]] || { echo "the Service still sends requests to $cat"; return 1; }
  [[ $(wc -w <<<"$names") == 3 ]] || { echo "the Service has these Pods: $names"; return 1; }
}

check 2 "The name of the Pod" right_name
check 3 "The Pod still runs, and the Service only has other ones" only_dogs
