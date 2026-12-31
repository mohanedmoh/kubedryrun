# The status of the Pod says for each container which image really runs
kubectl -n notary get pods -l app=seal -o json |
  jq -r '.items[0].status | (.initContainerStatuses + .containerStatuses)[] | "\(.name) \(.imageID)"'

image() {
  kubectl -n notary get pods -l app=seal -o json |
    jq -r --arg name "$1" '.items[0].status | (.initContainerStatuses + .containerStatuses)[] | select(.name == $name).imageID'
}
kubectl -n notary set image deployment seal "warm-up=$(image warm-up)" "web=$(image web)" "stamp=$(image stamp)"
kubectl -n notary rollout status deployment seal --timeout=60s
